# Django ChatGPT with RAG Functionality

A Django-based ChatGPT application with Retrieval-Augmented Generation (RAG) capabilities for PDF document analysis.

## Features

- **Chat Interface**: Interactive chat with Gemini AI models
- **RAG Mode**: Upload PDF documents and ask questions about their content
- **Chat Memory**: Persistent conversation history across sessions
- **User Authentication**: Sign up, login, and user-specific threads
- **Document Processing**: Automatic PDF text extraction and chunking
- **Vector Embeddings**: Semantic search through document content
- **Multiple AI Models**: Support for various Gemini model variants

## Tech Stack

- **Backend**: Django 5.2.6
- **AI**: Google Gemini API (gemini-1.5-flash)
- **Database**: SQLite (development)
- **PDF Processing**: PyPDF
- **Vector Embeddings**: Google AI Embeddings API

## Installation

1. Clone the repository:
```bash
git clone https://github.com/subakrish-web/chatgpt.git
cd chatgpt/chatgpt-django/chatgpt-django
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables in `.env`:
```env
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-1.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004
DJANGO_SECRET_KEY=your_secret_key
```

4. Run migrations:
```bash
python manage.py migrate
```

5. Start the development server:
```bash
python manage.py runserver 127.0.0.1:8080
```

## Usage

1. **Sign Up/Login**: Create an account or login
2. **Normal Chat**: Start conversations with the AI assistant
3. **RAG Mode**: 
   - Switch to "RAG (PDFs)" mode
   - Upload PDF documents
   - Ask questions about the document content
   - Get answers with source citations

## Project Structure

```
chatgpt-django/
├── manage.py
├── requirements.txt
├── .env
├── chatgptdj/          # Django project settings
├── core/               # Main app
│   ├── models.py      # Thread, Message, Document, Chunk models
│   ├── views.py       # Chat, RAG, and authentication views
│   ├── templates/     # HTML templates
│   └── migrations/    # Database migrations
└── media/docs/        # Uploaded PDF files
```

## Key Features Implemented

- ✅ Fixed Gemini model selection (no more 404 errors)
- ✅ Robust chat memory with deterministic ordering
- ✅ RAG functionality with PDF processing
- ✅ Vector embeddings for semantic search
- ✅ Keyword fallback when embeddings unavailable
- ✅ User authentication and thread management
- ✅ Document upload and processing
- ✅ Citation tracking for RAG responses

## API Configuration

The app uses Google's Gemini API. Make sure to:
- Get an API key from Google AI Studio
- Set `GEMINI_API_KEY` in your `.env` file
- Use supported model names (gemini-1.5-flash, gemini-1.5-pro, etc.)

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is open source and available under the MIT License.
