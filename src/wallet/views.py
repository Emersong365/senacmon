from django.shortcuts import render

def wallet_home(request):
    return render(request, 'wallet/home.html')


# Create your views here.
