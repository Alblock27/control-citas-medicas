from django.shortcuts import render, redirect
from django.contrib import messages
# importa tus formularios reales
# from .forms import ProfileForm, ChangePasswordForm

def perfil_view(request):
    usuario = request.user
    if request.method == 'POST':
        if request.POST.get('form_type') == 'password':
            password_form = ChangePasswordForm(request.POST, user=request.user)
            profile_form = ProfileForm(instance=usuario)
            if password_form.is_valid():
                # adaptar según tu form.save() / set_password()
                password_form.save()
                messages.success(request, 'Contraseña actualizada.')
                return redirect('perfil')
        else:
            profile_form = ProfileForm(request.POST, instance=usuario)
            password_form = ChangePasswordForm(user=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, 'Perfil actualizado.')
                return redirect('perfil')
    else:
        profile_form = ProfileForm(instance=usuario)
        password_form = ChangePasswordForm(user=request.user)

    return render(request, 'opciones/perfil.html', {
        'form': profile_form,
        'password_form': password_form,
        'usuario': usuario,
    })