from django.db import models
from django.contrib.auth import get_user_model


User = get_user_model()


class Thread(models.Model):
    MODE_NORMAL = 'normal'
    MODE_RAG = 'rag'
    MODE_CHOICES = [
        (MODE_NORMAL, 'Normal'),
        (MODE_RAG, 'RAG'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='threads')
    title = models.CharField(max_length=200)
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default=MODE_NORMAL)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return f"{self.title} ({self.mode})"


class Message(models.Model):
    ROLE_USER = 'user'
    ROLE_ASSISTANT = 'assistant'
    ROLE_SYSTEM = 'system'
    ROLE_CHOICES = [
        (ROLE_USER, 'User'),
        (ROLE_ASSISTANT, 'Assistant'),
        (ROLE_SYSTEM, 'System'),
    ]

    thread = models.ForeignKey(Thread, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # Order deterministically to preserve chat history even when timestamps collide
        ordering = ['created_at', 'id']


class Document(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='documents')
    thread = models.ForeignKey(Thread, null=True, blank=True, on_delete=models.CASCADE, related_name='documents')
    file = models.FileField(upload_to='docs/')
    original_name = models.CharField(max_length=255)
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.original_name


class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='chunks')
    page_number = models.IntegerField(default=0)
    position = models.IntegerField(default=0)
    text = models.TextField()
    # store vector as JSON list for sqlite; in production use pgvector
    embedding = models.JSONField(default=list)

    class Meta:
        indexes = [
            models.Index(fields=['document', 'page_number']),
        ]

# Create your models here.
