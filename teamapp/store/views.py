import dateparser
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import render
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework import viewsets
from rest_framework_simplejwt.authentication import JWTAuthentication
from store import models, mqtt_commands
from . import serializers
from . import utils



@login_required(login_url='/login/')
def index(request):
    stock = models.Stock.objects.all()
    return render(request, 'store/index.html', {'stock': stock})

