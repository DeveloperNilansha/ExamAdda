from django.db import models
from django.contrib.auth.models import User


class MockTest(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    duration_minutes = models.PositiveIntegerField(default=180)
    neg_mcq_ratio = models.DecimalField(max_digits=5, decimal_places=2, default=0.33)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    QTYPE_CHOICES = (
        ("MCQ", "MCQ"),
        ("NUM", "Numerical"),
    )

    mock = models.ForeignKey(MockTest, on_delete=models.CASCADE, related_name="questions")
    order = models.PositiveIntegerField(default=1)
    qtype = models.CharField(max_length=3, choices=QTYPE_CHOICES, default="MCQ")

    text = models.TextField(blank=True)
    image = models.ImageField(upload_to="questions/", null=True, blank=True)

    marks = models.DecimalField(max_digits=6, decimal_places=2, default=1.0)

    # MCQ
    option_a = models.CharField(max_length=500, blank=True)
    option_b = models.CharField(max_length=500, blank=True)
    option_c = models.CharField(max_length=500, blank=True)
    option_d = models.CharField(max_length=500, blank=True)
    correct_mcq = models.CharField(
        max_length=1, choices=(("A","A"),("B","B"),("C","C"),("D","D")), blank=True
    )

    # Numerical
    correct_num = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    tolerance = models.DecimalField(max_digits=10, decimal_places=4, default=0.0)

    def __str__(self):
        return f"{self.mock.title} - Q{self.order}"


class Attempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    mock = models.ForeignKey(MockTest, on_delete=models.CASCADE)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    score = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_submitted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.email} - {self.mock.title}"


class Response(models.Model):
    attempt = models.ForeignKey(Attempt, on_delete=models.CASCADE, related_name="responses")
    question = models.ForeignKey(Question, on_delete=models.CASCADE)

    # User answer
    selected_mcq = models.CharField(max_length=1, blank=True)
    typed_num = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)

    #  NEW: Optional user explanation
    explanation = models.TextField(blank=True)

    # Evaluation
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    def __str__(self):
        return f"Attempt {self.attempt.id} - Q{self.question.order}"
