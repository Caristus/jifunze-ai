from django.shortcuts import render
from django.contrib.auth.decorators import login_required
@login_required(login_url="/accounts/login/")
def generator_page(request):
    return render(request, "teacher_studio/generator.html")
