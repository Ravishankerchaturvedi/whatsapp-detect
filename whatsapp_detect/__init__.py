"""Detect contact-ready WhatsApp paths in a web page."""

from .detector import detect, fetch_page, scan_page, wa_href_kind

__all__ = ["detect", "fetch_page", "scan_page", "wa_href_kind"]
