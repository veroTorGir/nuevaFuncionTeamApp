import logging
from django.shortcuts import render, redirect

logger = logging.getLogger(__name__)



def index(request):

    return render(request, 'authentication/index.html')