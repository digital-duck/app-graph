import functools
import secrets
from collections.abc import Mapping
from typing import Any, Generic, TypeVar

import phonenumbers
import pycountry
import pytz
from fastapi import Request, status
from starlette.templating import _TemplateResponse
from wtforms import (
    BooleanField,
    DateField,
    DateTimeLocalField,
    Field,
    Form,
    FormField,
    HiddenField,
    IntegerField,
    PasswordField,
    SelectField,
    SelectMultipleField,
    StringField,
    TelField,
    ValidationError,
    validators,
    widgets,
)
from wtforms.csrf.core import CSRF
from wtforms.utils import unset_value

from fief.locale import get_translations
from fief.locale import gettext_lazy as _
from fief.middlewares.csrf import CSRF_ATTRIBUTE_NAME
from fief.models import UserField, UserFieldType
from fief.services.password import PasswordValidation
from fief.settings import settings
from fief.templates import templates

SUBMIT_METHODS = {"POST", "PUT", "PATCH"}


class CSRFCookieMissingRequest(TypeError):
    def __init__(self) -> None:
        super().__init__("Must provide a Request object for CSRF to work.")


class CSRFCookie(CSRF):
    def setup_form(self, form: Form):
        self.form_meta = form.meta
        return super().setup_form(form)

    def generate_csrf_token(self, csrf_token_field: Field):
        token = self.get_challenge_csrf_token()
        if token is None:
            token = secrets.token_urlsafe()
            self.request.scope[CSRF_ATTRIBUTE_NAME] = token
        return token

    def validate_csrf_token(self, form: Form, field: Field):
        token = field.data
        cookie_token = self.get_challenge_csrf_token()
        if (
            not token
            or not cookie_token
            or not secrets.compare_digest(
                token.encode("utf-8"), cookie_token.encode("utf-8")
            )
        ):
            raise ValidationError(field.gettext("CSRF failed."))

    def get_challenge_csrf_token(self) -> str | None:
        return self.request.cookies.get(self.form_meta.csrf_cookie_name)

    @property
    def request(self) -> Request:
        try:
            return self.form_meta.request
        except AttributeError as e:
            raise CSRFCookieMissingRequest() from e


class BaseForm(Form):
    class Meta:
        def get_translations(self, languages):
            return get_translations(domain="wtforms")


class CSRFBaseForm(BaseForm):
    class Meta(BaseForm.Meta):
        csrf = settings.csrf_check_enabled
        csrf_class = CSRFCookie
        csrf_cookie_name = settings.csrf_cookie_name


F = TypeVar("F", bound=BaseForm)


class FormHelper(Generic[F]):
    def __init__(
        self,
        form_class: type[F],
        template: str,
        *,
        request: Request,
        object: Any | None = None,
        data: Any | None = None,
        context: dict | None = None,
    ):
        self.form_class = form_class
        self.template = template
        self.request = request
        self.object = object
        self.data = data
        self.context = context if context is not None else {}
        self._form: F | None = None
        self._valid: bool | None = None

    async def get_form(self) -> F:
        if self._form is None:
            formdata = None
            if self.request.method in SUBMIT_METHODS:
                formdata = await self.request.form()
            self._form = self.form_class(
                formdata=formdata,
                obj=self.object,
                data=self.data,
                meta={"request": self.request},
            )
            self.context["form"] = self._form
        return self._form

    async def is_submitted_and_valid(self) -> bool:
        if self.request.method in SUBMIT_METHODS:
            form = await self.get_form()
            self._valid = form.validate()
            return self._valid
        return False

    async def get_response(self) -> _TemplateResponse:
        await self.get_form()
        status_code = status.HTTP_200_OK
        if self._valid is False:
            status_code = status.HTTP_400_BAD_REQUEST
        return templates.TemplateResponse(
            self.request, self.template, self.context, status_code=status_code
        )

    async def get_error_response(
        self,
        error: str,
        error_code: str,
        *,
        fatal: bool = False,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> _TemplateResponse:
        await self.get_form()
        self.context["error"] = error
        self.context["fatal_error"] = fatal
        return templates.TemplateResponse(
            self.request,
            self.template,
            self.context,
            status_code=status_code,
            headers={"X-Fief-Error": error_code},
        )


class ComboboxSelectField(HiddenField):
    def __init__(
        self,
        *args,
        query_endpoint_path: str,
        query_parameter_name: str = "query",
        value_attr: str = "id",
        label_attr: str = "name",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.query_endpoint_path = query_endpoint_path
        self.query_parameter_name = query_parameter_name
        self.value_attr = value_attr
        self.label_attr = label_attr

    def _value(self):
        return getattr(self.data, self.value_attr, None) or ""


class ComboboxSelectMultipleField(SelectMultipleField):
    def __init__(
        self,
        *args,
        query_endpoint_path: str,
        query_parameter_name: str = "query",
        value_attr: str = "id",
        label_attr: str = "name",
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.query_endpoint_path = query_endpoint_path
        self.query_parameter_name = query_parameter_name
        self.value_attr = value_attr
        self.label_attr = label_attr

    def iter_choices(self):
        selected_values = [
            getattr(item, self.value_attr, item) for item in self.data or []
        ]
        for choice in self.choices or []:
            if isinstance(choice, (list, tuple)):
                value, label = choice[0], choice[1]
            else:
                value = label = choice
            yield (value, label, value in selected_values, {})

    def process_data(self, value):
        try:
            self.data = list(value)
        except (ValueError, TypeError):
            self.data = None


class SelectMultipleFieldCheckbox(SelectMultipleField):
    widget = widgets.ListWidget()
    option_widget = widgets.CheckboxInput()


class TimezoneField(SelectField):
    def __init__(self, *args, **kwargs):
        kwargs["choices"] = [""] + sorted(pytz.common_timezones)
        super().__init__(*args, **kwargs)


def empty_string_to_none(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value


class PhoneNumberField(TelField):
    def process_data(self, value):
        if value is None or value is unset_value:
            self.data = None
        else:
            self.data = self._parse(value)

    def process_formdata(self, valuelist):
        if valuelist:
            self.data = self._parse(valuelist[0])

    def _parse(self, value: str) -> str:
        try:
            phone_number = phonenumbers.parse(value)
        except phonenumbers.NumberParseException as e:
            raise ValueError(_("The country code is missing.")) from e
        if not phonenumbers.is_valid_number(phone_number):
            raise ValueError(_("This phone number is invalid."))
        return phonenumbers.format_number(
            phone_number, phonenumbers.PhoneNumberFormat.E164
        )


class CountryField(SelectField):
    def __init__(self, *args, **kwargs):
        kwargs["choices"] = [("", "")] + [
            (country.alpha_2, country.name)
            for country in sorted(pycountry.countries, key=lambda c: c.name)
        ]
        super().__init__(*args, **kwargs)


class AddressForm(BaseForm):
    def __init__(self, *args, required: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.required = required

    line1 = StringField(
        _("Address line 1"),
        validators=[validators.DataRequired()],
        render_kw={"autocomplete": "address-line1"},
    )
    line2 = StringField(
        _("Address line 2"),
        validators=[validators.Optional()],
        filters=[empty_string_to_none],
        render_kw={"autocomplete": "address-line2"},
    )
    postal_code = StringField(
        _("Postal code"),
        validators=[validators.DataRequired()],
        render_kw={"autocomplete": "postal-code"},
    )
    city = StringField(
        _("City"),
        validators=[validators.DataRequired()],
        render_kw={"autocomplete": "address-level2"},
    )
    state = StringField(
        _("State"),
        validators=[validators.Optional()],
        filters=[empty_string_to_none],
        render_kw={"autocomplete": "address-level1"},
    )
    country = CountryField(
        _("Country"),
        validators=[validators.DataRequired()],
        render_kw={"autocomplete": "country"},
    )

    def validate(self, extra_validators=None):
        if not self.required and self.data is None:
            return True
        return super().validate(extra_validators)

    @property
    def data(self):
        data = super().data
        if all(value is None or value == "" for value in data.values()):
            return None
        return data


class AddressFormField(FormField):
    def __init__(self, *args, required: bool = True, **kwargs):
        super().__init__(
            functools.partial(AddressForm, required=required),
            *args,
            separator=".",
            **kwargs,
        )


class PasswordValidator:
    def __init__(self) -> None:
        self.field_flags = {"password_validator": True}
        self.min_length = settings.password_min_length
        self.min_score = settings.password_min_score

    def __call__(self, form: Form, field: Field) -> Any:
        if field.data:
            result = PasswordValidation.validate(
                field.data, min_length=self.min_length, min_score=self.min_score
            )
            field.flags.password_strength_score = result.score
            if not result.valid:
                for message in result.messages:
                    field.errors.append(message)
                raise ValidationError()


class PasswordCreateFieldForm(BaseForm):
    password = PasswordField(
        _("Password"),
        widget=widgets.PasswordInput(hide_value=False),
        validators=[validators.InputRequired(), PasswordValidator()],
        render_kw={"autocomplete": "new-password"},
    )


USER_FIELD_FORM_FIELD_MAP: Mapping[UserFieldType, type[Field]] = {
    UserFieldType.STRING: StringField,
    UserFieldType.INTEGER: IntegerField,
    UserFieldType.BOOLEAN: BooleanField,
    UserFieldType.DATE: DateField,
    UserFieldType.DATETIME: DateTimeLocalField,
    UserFieldType.CHOICE: SelectField,
    UserFieldType.PHONE_NUMBER: PhoneNumberField,
    UserFieldType.ADDRESS: AddressFormField,
    UserFieldType.TIMEZONE: TimezoneField,
}


def get_form_field(user_field: UserField) -> Field:
    field_class = USER_FIELD_FORM_FIELD_MAP[user_field.type]
    required = user_field.configuration.get("required", False)

    field_kwargs: dict[str, Any] = {
        "label": user_field.name,
        "validators": [
            validators.InputRequired() if required else validators.Optional()
        ],
        "default": user_field.configuration.get("default"),
    }

    if user_field.type == UserFieldType.STRING:
        field_kwargs["filters"] = [empty_string_to_none]
    elif user_field.type == UserFieldType.CHOICE:
        field_kwargs["choices"] = user_field.configuration.get("choices")
    elif user_field.type == UserFieldType.PHONE_NUMBER:
        field_kwargs["render_kw"] = {
            "placeholder": "+42102030405",
            "autocomplete": "tel",
        }
    elif user_field.type == UserFieldType.ADDRESS:
        field_kwargs["required"] = required
        del field_kwargs["validators"]

    return field_class(**field_kwargs)