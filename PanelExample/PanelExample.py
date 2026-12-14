"""Show how a plug-in adds a panel to Nion Swift, built with the declarative UI of nionui.

The panel holds a line edit, whose text is logged when editing finishes, and a button which clears it.

For the declarative UI in general, see the UI demo in nionui, ``nionui/nionui_app/nionui_examples/ui_demo``.
"""

from __future__ import annotations

# standard libraries
import gettext
import logging
import typing

# third party libraries
# None

# local libraries
from nion.swift import Facade
from nion.swift import Panel
from nion.swift import Workspace
from nion.ui import Declarative

if typing.TYPE_CHECKING:
    from nion.swift import DocumentController
    from nion.swift.model import Persistence

_ = gettext.gettext

PANEL_ID = "example-panel"


class PanelExampleHandler(Declarative.Handler):

    def __init__(self) -> None:
        super().__init__()
        self.__text = str()
        u = Declarative.DeclarativeUI()
        # "@binding(text)" binds the line edit to the text property below, in both directions.
        line_edit = u.create_line_edit(text="@binding(text)", on_editing_finished="editing_finished")
        edit_row = u.create_row(u.create_label(text=_("Edit Field")), u.create_spacing(12), line_edit, u.create_stretch())
        button_row = u.create_row(u.create_push_button(text=_("Push Me"), on_clicked="button_clicked"), u.create_stretch())
        self.ui_view = u.create_column(u.create_spacing(8), edit_row, button_row, u.create_spacing(8), u.create_stretch())

    @property
    def text(self) -> str:
        return self.__text

    @text.setter
    def text(self, value: str) -> None:
        self.__text = value
        # tell the bound line edit that the text changed.
        self.notify_property_changed("text")

    def editing_finished(self, widget: Declarative.UIWidget, text: str) -> None:
        logging.debug(text)
        widget.request_refocus()

    def button_clicked(self, widget: Declarative.UIWidget) -> None:
        self.text = str()


class PanelExample(Panel.Panel):

    def __init__(self, document_controller: DocumentController.DocumentController, panel_id: str, properties: Persistence.PersistentDictType) -> None:
        super().__init__(document_controller, panel_id, _("Example"))
        self.widget = Declarative.DeclarativeWidget(document_controller.ui, document_controller.event_loop, PanelExampleHandler())


class PanelExampleExtension:

    # required for Swift to recognize this as an extension class.
    extension_id = "nion.swift.examples.panel_example"

    def __init__(self, api_broker: Facade.APIBroker) -> None:
        # check that this version of Swift provides the API; the panel itself does not use it.
        api_broker.get_api(version="~1.0", ui_version="~1.0")
        Workspace.WorkspaceManager().register_panel(PanelExample, PANEL_ID, _("Example"), ["left", "right"], "right")

    def close(self) -> None:
        # close is called when the extension is unloaded.
        Workspace.WorkspaceManager().unregister_panel(PANEL_ID)
