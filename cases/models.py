from django.db import models
from django.conf import settings
# Create your models here.
class Case(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cases'
    )
    title = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.title
class SourceDocument(models.Model):
    case = models.ForeignKey(Case, on_delete=models.CASCADE, related_name='source_documents')
    content = models.TextField()
    original_filename = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.original_filename or "Source Document"

