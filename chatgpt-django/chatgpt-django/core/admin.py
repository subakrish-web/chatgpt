from django.contrib import admin
from .models import Thread, Message, Document, Chunk


@admin.register(Thread)
class ThreadAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'title', 'mode', 'created_at')
    list_filter = ('mode', 'created_at')
    search_fields = ('title', 'user__username')


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'thread', 'role', 'created_at')
    list_filter = ('role', 'created_at')
    search_fields = ('thread__title', 'content')


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'thread', 'original_name', 'processed', 'created_at')
    list_filter = ('processed', 'created_at')
    search_fields = ('original_name',)


@admin.register(Chunk)
class ChunkAdmin(admin.ModelAdmin):
    list_display = ('id', 'document', 'page_number', 'position')
    list_filter = ('page_number',)
    search_fields = ('document__original_name', 'text')

# Register your models here.
