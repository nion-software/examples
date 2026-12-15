# standard libraries
import contextlib
import gettext
import logging
import threading
import time

# third party libraries
# None

# local libraries
from nion.swift import Facade

_ = gettext.gettext

# the hardware source ids of the scan and the ronchigram camera of the nionswift-usim simulator.
SCAN_ID = "usim_scan_device"
CAMERA_ID = "usim_ronchigram_camera"


class MenuItem1Delegate:

    def __init__(self, api: Facade.API_1) -> None:
        self.__api = api
        self.menu_item_name = _("Record 1")  # menu item name

    def menu_item_execute(self, document_window: Facade.DocumentWindow) -> None:
        scan = self.__api.get_hardware_source_by_id(SCAN_ID, "1")
        if not scan:
            logging.error("Hardware source '%s' was not found. Is the simulator installed?", SCAN_ID)
            return

        # record 1 makes a blocking call to record, which returns the data when the frame is complete.
        def do_record() -> None:
            try:
                # start from the current scan settings and change only the size.
                frame_parameters = scan.get_frame_parameters()
                frame_parameters["pixel_size"] = 600, 600  # y, x
                xdatas = scan.record(frame_parameters)
                if not xdatas:
                    logging.warning("Record 1 returned no data.")
                for index, xdata in enumerate(xdatas):
                    if xdata is not None:
                        logging.info("Record 1 (%d): %s", index, xdata.dimensional_shape)
                    else:
                        logging.warning("Record 1 returned no data for result %d.", index)
            except Exception:
                # log the failure with its traceback and the name of the recording.
                logging.exception("Record 1 failed.")

        # record should be done in a thread so it doesn't lock the UI.
        threading.Thread(target=do_record).start()


class MenuItem2Delegate:

    def __init__(self, api: Facade.API_1) -> None:
        self.__api = api
        self.menu_item_name = _("Record 2")  # menu item name

    def menu_item_execute(self, document_window: Facade.DocumentWindow) -> None:
        scan = self.__api.get_hardware_source_by_id(SCAN_ID, "1")
        if not scan:
            logging.error("Hardware source '%s' was not found. Is the simulator installed?", SCAN_ID)
            return

        # record 2 starts a record task, which lets you do other work before grabbing the data. record 3 shows this.
        def do_record() -> None:
            try:
                # start from the current scan settings and change only the size.
                frame_parameters = scan.get_frame_parameters()
                frame_parameters["pixel_size"] = 500, 500  # y, x
                # record the first two channels. this also leaves them enabled in the scan.
                channels_enabled = [True, True, False, False]
                with contextlib.closing(scan.create_record_task(frame_parameters=frame_parameters, channels_enabled=channels_enabled)) as record_task:
                    xdatas = record_task.grab()
                if not xdatas:
                    logging.warning("Record 2 returned no data.")
                for index, xdata in enumerate(xdatas):
                    if xdata is not None:
                        logging.info("Record 2 (%d): %s", index, xdata.dimensional_shape)
                    else:
                        logging.warning("Record 2 returned no data for result %d.", index)
            except Exception:
                # log the failure with its traceback and the name of the recording.
                logging.exception("Record 2 failed.")

        # record should be done in a thread so it doesn't lock the UI.
        threading.Thread(target=do_record).start()


class MenuItem3Delegate:

    def __init__(self, api: Facade.API_1) -> None:
        self.__api = api
        self.menu_item_name = _("Record 3")  # menu item name

    def menu_item_execute(self, document_window: Facade.DocumentWindow) -> None:
        scan = self.__api.get_hardware_source_by_id(SCAN_ID, "1")
        if not scan:
            logging.error("Hardware source '%s' was not found. Is the simulator installed?", SCAN_ID)
            return
        camera = self.__api.get_hardware_source_by_id(CAMERA_ID, "1")
        if not camera:
            logging.error("Hardware source '%s' was not found. Is the simulator installed?", CAMERA_ID)
            return

        # record 3 grabs camera frames from a view task while a scan record task runs, and grabs the scan at the end.
        def do_record() -> None:
            try:
                # start from the current scan settings and change only the size.
                frame_parameters = scan.get_frame_parameters()
                frame_parameters["pixel_size"] = 500, 500  # y, x
                with contextlib.closing(scan.create_record_task(frame_parameters=frame_parameters)) as record_task:
                    logging.debug("start %s", time.time())
                    # start from the current camera settings and change only the exposure.
                    camera_parameters = camera.get_frame_parameters()
                    camera_parameters["exposure_ms"] = 10
                    frame_count = 0
                    with contextlib.closing(camera.create_view_task(frame_parameters=camera_parameters)) as camera_view:
                        while not record_task.is_finished:
                            logging.debug("%s: %s", time.time(), camera_view.grab_next_to_finish()[0].dimensional_shape)
                            frame_count += 1
                    logging.info("Record 3 grabbed %d camera frames while the scan recorded.", frame_count)
                    xdatas = record_task.grab()
                    logging.debug("end %s", time.time())
                if not xdatas:
                    logging.warning("Record 3 returned no data.")
                for index, xdata in enumerate(xdatas):
                    if xdata is not None:
                        logging.info("Record 3 (%d): %s", index, xdata.dimensional_shape)
                    else:
                        logging.warning("Record 3 returned no data for result %d.", index)
            except Exception:
                # log the failure with its traceback and the name of the recording.
                logging.exception("Record 3 failed.")

        # record should be done in a thread so it doesn't lock the UI.
        threading.Thread(target=do_record).start()


class ScanAcquisitionExtension:

    # required for Swift to recognize this as an extension class.
    extension_id = "nion.swift.examples.scan_acquisition"

    def __init__(self, api_broker: Facade.APIBroker) -> None:
        # grab the api object.
        api = api_broker.get_api(version="1", ui_version="1")
        # be sure to keep a reference or it will be closed immediately.
        self.__menu_item1_ref = api.create_menu_item(MenuItem1Delegate(api))
        self.__menu_item2_ref = api.create_menu_item(MenuItem2Delegate(api))
        self.__menu_item3_ref = api.create_menu_item(MenuItem3Delegate(api))

    def close(self) -> None:
        # close will be called when the extension is unloaded. in turn, close any references so they get closed. this
        # is not strictly necessary since the references will be deleted naturally when this object is deleted.
        self.__menu_item1_ref.close()
        self.__menu_item2_ref.close()
        self.__menu_item3_ref.close()
