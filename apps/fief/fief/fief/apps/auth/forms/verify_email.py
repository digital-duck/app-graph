from wtforms import HiddenField, validators

from fief.forms import CSRFBaseForm
from fief.locale import gettext_lazy as _


class VerifyEmailForm(CSRFBaseForm):
    class Meta:
        id = "verify-email-form"

    code = HiddenField(_("Verification code"), validators=[validators.InputRequired()])