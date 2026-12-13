from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm
from .models import CustomUser
from django.core.validators import RegexValidator

HOUSE_CHOICES = [
    ('gryffindor', 'Gryffindor'),
    ('hufflepuff', 'Hufflepuff'),
    ('ravenclaw', 'Ravenclaw'),
    ('slytherin', 'Slytherin'),
]

# LOGIN OPTIONS


class StudentRegistrationForm(forms.ModelForm):
    password = forms.CharField(
        max_length=4,
        min_length=4,
        widget=forms.PasswordInput(attrs={'inputmode': 'numeric'}),
        label="Llave (PIN de 4 dígitos):",
    )
    confirm_password = forms.CharField(
        max_length=4,
        min_length=4,
        widget=forms.PasswordInput(attrs={'inputmode': 'numeric'}),
        label="Confirma tu llave:"
    )

    class Meta:
        model = CustomUser
        fields = ['username', 'full_name', 'house', 'password']
        labels = {
            'username': "Usuario",
            'full_name': "Nombre Mágico",
            'house': "Casa de Hogwarts",
        }
        widgets = {
            'house': forms.Select(choices=HOUSE_CHOICES),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})

        self.fields['username'].widget.attrs.update({
            'data-bs-toggle': 'tooltip',
            'data-bs-placement': 'top',
            'title': 'Asegúrate de utilizar un nombre de usuario con el que seas identificable en WhatsApp.'
        })

        self.fields['full_name'].widget.attrs.update({
            'data-bs-toggle': 'tooltip',
            'data-bs-placement': 'top',
            'title': 'Asegúrate de utilizar un nombre mágico con el que seas identificable en WhatsApp.'
        })

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if " " in username:
            raise forms.ValidationError(
                "El nombre de usuario no debe contener espacios.")

        if CustomUser.objects.filter(username=username).exists():
            raise forms.ValidationError(
                "Este nombre de usuario ya está en uso.")

        return username

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name')

        if CustomUser.objects.filter(full_name=full_name).exists():
            raise forms.ValidationError(
                "Este nombre mágico ya está registrado.")

        return full_name

    def clean(self):
        cleaned_data = super().clean()

        password = self.cleaned_data.get('password')
        confirm = self.cleaned_data.get('confirm_password')

        if not password.isdigit() or not confirm.isdigit():
            self.add_error('password', "La llave debe contener solo números.")
            raise forms.ValidationError("La llave debe contener solo números.")

        if password and confirm and password != confirm:
            self.add_error("confirm_password", "Las llaves no coinciden.")
            raise forms.ValidationError("Las llaves no coinciden.")

        return cleaned_data


class StudentLoginForm(forms.Form):
    username = forms.CharField(label="Nombre de usuario", max_length=150)
    password = forms.CharField(label="Llave",
                               max_length=4,
                               min_length=4,
                               widget=forms.PasswordInput(attrs={'inputmode': 'numeric'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()

        password = self.cleaned_data.get('password')
        if password and not password.isdigit():
            self.add_error('password', "La llave debe contener solo números.")

        return cleaned_data


# PROFILE OPTIONS

class EditProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'full_name']

        labels = {
            'username': "Usuario",
            'full_name': "Nombre Mágico",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if " " in username:
            raise forms.ValidationError(
                "El nombre de usuario no debe contener espacios.")

        if CustomUser.objects.filter(username=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "Este nombre de usuario ya está en uso por otro estudiante.")

        return username

    def clean_full_name(self):
        full_name = self.cleaned_data.get('full_name')

        if CustomUser.objects.filter(full_name=full_name).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(
                "Este nombre mágico ya está registrado por otra persona.")

        return full_name


class CustomPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(
        max_length=4,
        min_length=4,
        widget=forms.PasswordInput(
            attrs={'class': 'form-control', 'inputmode': 'numeric'}),
        label="Llave actual"
    )
    new_password1 = forms.CharField(
        max_length=4,
        min_length=4,
        widget=forms.PasswordInput(
            attrs={'class': 'form-control', 'inputmode': 'numeric', 'placeholder': 'Nueva contraseña'}),
        label="Nueva llave (número de 4 dígitos)"
    )
    new_password2 = forms.CharField(
        max_length=4,
        min_length=4,
        widget=forms.PasswordInput(
            attrs={'class': 'form-control', 'inputmode': 'numeric', 'placeholder': 'Confirmar nueva contraseña'}),
        label="Confirmar nueva llave"
    )

    def clean_new_password1(self):
        password1 = self.cleaned_data.get('new_password1')

        if password1 and not password1.isdigit():
            raise forms.ValidationError(
                "La llave debe contener solo números.")
        return password1


    def clean_new_password2(self):
        password2 = self.cleaned_data.get('new_password2')

        if password2 and not password2.isdigit():
            raise forms.ValidationError(
                "La llave debe contener solo números.")
        return password2


    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')

        if password1 and password2 and password1 != password2:
            self.add_error('new_password2', "Las llaves no coinciden.")
        
        return cleaned_data


# USER CREATION AS ADMIN

class AdminUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'role', 'is_staff', 'house', 'password']
