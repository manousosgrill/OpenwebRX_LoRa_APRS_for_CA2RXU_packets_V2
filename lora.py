from owrx.toolbox import TextParser
from owrx.reporting import ReportingEngine
from owrx.aprs import AprsParser, thirdpartyeRegex

import base64
import json
import logging
import re

logger = logging.getLogger(__name__)


class LoraParser(TextParser):
    def __init__(self, service: bool = False):
        super().__init__(filePrefix="LORA", service=service)
        self.aprsParser = AprsParser()

    def setDialFrequency(self, frequency: int) -> None:
        super().setDialFrequency(frequency)
        self.aprsParser.setDialFrequency(frequency)

    def parse(self, msg: bytes):
        try:
            out = json.loads(msg)
        except Exception:
            return msg.decode("utf-8") + "\n"

        out["mode"] = "LORA"

        if self.frequency:
            out["freq"] = self.frequency

        if "payload" in out:
            try:
                payload = self.parsePayload(
                    out,
                    base64.b64decode(out["payload"])
                )

                if payload:
                    return payload

            except Exception as e:
                logger.error(
                    "Exception parsing LoRa payload: %s",
                    str(e)
                )

        ReportingEngine.getSharedInstance().spot(out)

        return out

    # Parse LoRa payload by type
    def parsePayload(self, out, data: bytes):
        if (
            len(data) > 3
            and data[0] == 0x3C
            and data[1] == 0xFF
            and data[2] == 0x01
        ):
            return self.parseAprs(out, data[3:])

        return None

    # Parse LoRa APRS payload
    def parseAprs(self, out, data: bytes):
        logger.debug(
            "LORA APRS RAW HEX: %s",
            data.hex(" ")
        )

        logger.debug(
            "LORA APRS RAW REPR: %r",
            data
        )

        # Invalid UTF-8 normally means a corrupted packet. Do not guess at its
        # contents, because anything parsed here also gets sent to APRS-IS.
        try:
            payload = data.decode("utf-8").strip()
        except UnicodeDecodeError as e:
            logger.warning("Dropping corrupted LoRa APRS packet: %s", e)
            return None

        # Cut at NUL or line breaks, which can precede trailing binary data
        payload = re.split("[\\x00\\r\\n]", payload, maxsplit=1)[0]

        logger.debug(
            "LORA APRS DECODED: %r",
            payload
        )

        matches = thirdpartyeRegex.match(payload)

        if not matches:
            logger.warning(
                "Couldn't parse LoRa APRS payload: %r",
                payload
            )
            return None

        source = matches.group(1).upper()
        path = matches.group(2).split(",")
        info = matches.group(6)

        logger.debug(
            "LORA APRS PARSED source=%r destination=%r "
            "path=%r info=%r",
            source,
            path[0] if path else "",
            path[1:] if len(path) > 1 else [],
            info
        )

        return self.aprsParser.process({
            "source": source,
            "destination": path[0] if path else "",
            "path": path[1:] if len(path) > 1 else [],
            "data": info.encode("utf-8"),
            "raw": data.hex().upper(),
        })
