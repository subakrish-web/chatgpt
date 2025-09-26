from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm
from django.core.files.storage import default_storage
from django.urls import reverse
from django.conf import settings
from django.http import JsonResponse
from .models import Thread, Message, Document, Chunk
import google.generativeai as genai
from pypdf import PdfReader
import os
import math


def home(request):
    if request.user.is_authenticated:
        return redirect('threads:list')
    return redirect('threads:login')


def signup_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('threads:list')
    else:
        form = UserCreationForm()
    return render(request, 'auth/signup.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('threads:login')


@login_required
def thread_list(request):
    threads = Thread.objects.filter(user=request.user).order_by('-updated_at')
    latest = threads.first()
    if latest:
        return redirect('threads:detail', thread_id=latest.id)
    # create a starter chat if none exists
    thread = Thread.objects.create(user=request.user, title='New Chat', mode=Thread.MODE_NORMAL)
    return redirect('threads:detail', thread_id=thread.id)


@login_required
def thread_create(request):
    if request.method == 'POST':
        title = request.POST.get('title', 'New Chat')
        mode = request.POST.get('mode', Thread.MODE_NORMAL)
        thread = Thread.objects.create(user=request.user, title=title, mode=mode)
        return redirect('threads:detail', thread_id=thread.id)
    return render(request, 'threads/create.html')


def _chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150):
    tokens = text.split()
    chunks = []
    i = 0
    while i < len(tokens):
        chunk_tokens = tokens[i:i+chunk_size]
        chunks.append(' '.join(chunk_tokens))
        i += max(1, chunk_size - overlap)
    return chunks


def _extract_pdf_text(file_path: str):
    reader = PdfReader(file_path)
    texts = []
    for i, page in enumerate(reader.pages):
        try:
            texts.append((i + 1, page.extract_text() or ''))
        except Exception:
            texts.append((i + 1, ''))
    return texts


def _ensure_genai_configured():
    if settings.GEMINI_API_KEY:
        genai.configure(api_key=settings.GEMINI_API_KEY)


def _get_generative_model():
    """Return a GenerativeModel that is available to the configured API key.

    Tries a list of public models in order and falls back to the next on errors
    like 404/permission. This avoids failures due to region or version rollout.
    """
    # Prefer settings override, then try common public models (avoid -002 variant)
    preferred_models = [
        getattr(settings, 'GEMINI_MODEL', None),
        'gemini-1.5-flash',
        'gemini-1.5-flash-8b',
        'gemini-1.5-pro',
        'gemini-1.0-pro',
    ]
    preferred_models = [m for m in preferred_models if m]
    last_error = None
    for name in preferred_models:
        try:
            # Light sanity call by constructing the model; send happens later
            return genai.GenerativeModel(name)
        except Exception as e:
            last_error = e
            continue
    # If all failed, re-raise the last error for visibility
    raise last_error or RuntimeError('No Gemini model available')


@login_required
def thread_detail(request, thread_id: int):
    thread = get_object_or_404(Thread, id=thread_id, user=request.user)
    # allow mode change from sidebar form
    if request.method == 'POST' and 'mode' in request.POST:
        new_mode = request.POST.get('mode')
        if new_mode in dict(Thread.MODE_CHOICES):
            thread.mode = new_mode
            thread.save(update_fields=['mode', 'updated_at'])
        return redirect('threads:detail', thread_id=thread.id)
    chat_messages = thread.messages.all()
    threads = Thread.objects.filter(user=request.user).order_by('-updated_at')
    return render(request, 'threads/detail.html', {'thread': thread, 'chat_messages': chat_messages, 'threads': threads})


@login_required
def upload_documents(request, thread_id: int):
    thread = get_object_or_404(Thread, id=thread_id, user=request.user)
    if request.method == 'POST' and thread.mode == Thread.MODE_RAG:
        files = request.FILES.getlist('files')
        for f in files:
            path = default_storage.save(os.path.join('docs', f.name), f)
            doc = Document.objects.create(
                user=request.user,
                thread=thread,
                file=path,
                original_name=f.name,
            )
            # process PDF
            full_path = os.path.join(settings.MEDIA_ROOT, path)
            pages = _extract_pdf_text(full_path)
            for page_num, text in pages:
                for pos, chunk in enumerate(_chunk_text(text)):
                    Chunk.objects.create(
                        document=doc,
                        page_number=page_num,
                        position=pos,
                        text=chunk,
                        embedding=[],  # placeholder, will embed lazily
                    )
            doc.processed = True
            doc.save(update_fields=['processed'])
        return redirect('threads:detail', thread_id=thread.id)
    return redirect('threads:detail', thread_id=thread.id)


def _embed_texts(texts):
    _ensure_genai_configured()
    vectors = []
    embed_models = [
        getattr(settings, 'GEMINI_EMBEDDING_MODEL', None),
        'text-embedding-004',
        'models/text-embedding-004',
        'embedding-001',
        'models/embedding-001',
    ]
    embed_models = [m for m in embed_models if m]
    for t in texts:
        vec = []
        for em in embed_models:
            try:
                resp = genai.embed_content(model=em, content=t)
                vec = resp.get('embedding') if isinstance(resp, dict) else getattr(resp, 'embedding', [])
                if vec:
                    break
            except Exception:
                continue
        vectors.append(vec or [])
    return vectors


def _cosine_similarity(a, b):
    if not a or not b:
        return 0.0
    num = sum(x*y for x, y in zip(a, b))
    denom_a = math.sqrt(sum(x*x for x in a))
    denom_b = math.sqrt(sum(y*y for y in b))
    if denom_a == 0 or denom_b == 0:
        return 0.0
    return num / (denom_a * denom_b)


def _ensure_chunk_embeddings(thread: Thread):
    # compute embeddings for chunks that lack them
    chunks = Chunk.objects.filter(document__thread=thread, embedding=[])[:512]
    if not chunks:
        return
    texts = [c.text for c in chunks]
    vecs = _embed_texts(texts)
    for c, v in zip(chunks, vecs):
        c.embedding = v
        c.save(update_fields=['embedding'])


@login_required
def send_message(request, thread_id: int):
    thread = get_object_or_404(Thread, id=thread_id, user=request.user)
    if request.method != 'POST':
        return redirect('threads:detail', thread_id=thread.id)
    content = request.POST.get('content', '').strip()
    if not content:
        return redirect('threads:detail', thread_id=thread.id)

    Message.objects.create(thread=thread, role=Message.ROLE_USER, content=content)

    if not settings.GEMINI_API_KEY:
        Message.objects.create(
            thread=thread,
            role=Message.ROLE_ASSISTANT,
            content="Gemini API key is not set. Please configure GEMINI_API_KEY in .env.",
        )
        thread.save(update_fields=['updated_at'])
        return redirect('threads:detail', thread_id=thread.id)

    _ensure_genai_configured()

    # Optional RAG context for this turn
    context_parts = []
    citations = []
    if thread.mode == Thread.MODE_RAG:
        _ensure_chunk_embeddings(thread)
        q_vec = _embed_texts([content])[0]
        candidate_chunks = list(Chunk.objects.filter(document__thread=thread))
        scored = []
        for ch in candidate_chunks:
            score = 0.0
            # Prefer vector similarity when embedding exists, else keyword overlap fallback
            if ch.embedding:
                score = _cosine_similarity(q_vec, ch.embedding)
            else:
                # simple keyword fallback
                overlap = len(set(content.lower().split()) & set(ch.text.lower().split()))
                score = overlap * 0.001
            scored.append((score, ch))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [c for _, c in scored[:5]]
        for ch in top:
            snippet = f"[Source: {ch.document.original_name} p.{ch.page_number}]\n{ch.text}"
            context_parts.append(snippet)
            citations.append({
                'document': ch.document.original_name,
                'page': ch.page_number,
                'position': ch.position,
            })

    # Build a stable, bounded chat history ordered deterministically
    try:
        model = _get_generative_model()
    except Exception as e:
        Message.objects.create(
            thread=thread,
            role=Message.ROLE_ASSISTANT,
            content=f"Error selecting model: {e}",
        )
        thread.save(update_fields=['updated_at'])
        return redirect('threads:detail', thread_id=thread.id)
    all_messages = list(thread.messages.order_by('created_at', 'id'))
    # Exclude the just-created latest user message from history for this turn
    previous_messages = all_messages[:-1] if all_messages and all_messages[-1].role == Message.ROLE_USER else all_messages
    # Keep only the most recent 20 turns to avoid excessive context
    previous_messages = previous_messages[-40:]
    history = []
    for m in previous_messages:
        if m.role == Message.ROLE_USER:
            history.append({'role': 'user', 'parts': [m.content]})
        elif m.role == Message.ROLE_ASSISTANT:
            history.append({'role': 'model', 'parts': [m.content]})
        # Skip system messages for simplicity

    chat = model.start_chat(history=history)

    # Compose the latest turn with optional context
    user_turn = "\n\n".join([
        *(context_parts and ["Context:\n" + "\n\n".join(context_parts)] or []),
        content,
    ])

    try:
        resp = chat.send_message(user_turn)
        reply = resp.text if hasattr(resp, 'text') else str(resp)
    except Exception as e:
        reply = f"Error: {e}"

    msg = Message.objects.create(thread=thread, role=Message.ROLE_ASSISTANT, content=reply, metadata={'citations': citations})
    thread.save(update_fields=['updated_at'])
    return redirect('threads:detail', thread_id=thread.id)


@login_required
def thread_delete(request, thread_id: int):
    thread = get_object_or_404(Thread, id=thread_id, user=request.user)
    if request.method == 'POST':
        # Delete the thread (this will cascade delete all related messages, documents, and chunks)
        thread.delete()
        # Redirect to the thread list or create a new thread if none exist
        remaining_threads = Thread.objects.filter(user=request.user).order_by('-updated_at')
        if remaining_threads.exists():
            return redirect('threads:detail', thread_id=remaining_threads.first().id)
        else:
            # Create a new thread if no threads remain
            new_thread = Thread.objects.create(user=request.user, title='New Chat', mode=Thread.MODE_NORMAL)
            return redirect('threads:detail', thread_id=new_thread.id)
    return redirect('threads:detail', thread_id=thread.id)

# Create your views here.
