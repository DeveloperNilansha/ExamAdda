from django.urls import path
from . import views

urlpatterns = [
    path("", views.user_dashboard, name="user_dashboard"),

    path("mock/<int:mock_id>/start/", views.start_mock, name="start_mock"),

    path("attempt/<int:attempt_id>/take/", views.take_mock, name="take_mock"),
    path("attempt/<int:attempt_id>/result/", views.attempt_result, name="attempt_result"),
    path("history/", views.attempt_history, name="attempt_history"),
    path("admin/paste-question-image/", views.paste_question_image, name="paste_question_image"),
]
