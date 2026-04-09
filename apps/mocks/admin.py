from django.contrib import admin
from .models import MockTest, Question, Response, Attempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1

@admin.register(MockTest)
class MockTestAdmin(admin.ModelAdmin):
    list_display = ("title", "duration_minutes", "neg_mcq_ratio", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("title",)
    inlines = [QuestionInline]

@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("mock", "order", "qtype", "marks")
    list_filter = ("mock", "qtype")
    search_fields = ("text",)

    class Media:
        js = ("mocks/paste_image.js",)

    def save_model(self, request, obj, form, change):
        pasted_path = request.POST.get("pasted_image_path")

        # If user pasted image and didn't upload via file input, attach it
        if pasted_path and not obj.image:
            # move/attach by reopening saved file
            with default_storage.open(pasted_path, "rb") as f:
                obj.image.save(pasted_path.split("/")[-1], ContentFile(f.read()), save=False)

        super().save_model(request, obj, form, change)

@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ("user", "mock", "score", "is_submitted", "started_at")

@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question", "selected_mcq", "typed_num")
    search_fields = ("explanation",)
