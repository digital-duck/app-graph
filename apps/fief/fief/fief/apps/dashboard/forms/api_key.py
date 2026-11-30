# fief/apps/dashboard/forms/api_key.py
from wtforms import StringField, validators

from fief.forms import CSRFBaseForm
from fief.locale import gettext_lazy as _


class APIKeyCreateForm(CSRFBaseForm):
    name = StringField(_("Name"), validators=[validators.InputRequired()])