"""Tests for collectors/privacy_filter.py"""
import pytest
from collectors.privacy_filter import should_skip_content


# ---------------------------------------------------------------------------
# Regex pattern blocking
# ---------------------------------------------------------------------------

def test_blocks_password_pattern():
    assert should_skip_content("password=hunter2") is True


def test_blocks_password_colon():
    assert should_skip_content("password: s3cr3t") is True


def test_blocks_passwd_pattern():
    assert should_skip_content("passwd=abc123") is True


def test_blocks_credit_card():
    assert should_skip_content("card: 1234 5678 9012 3456") is True


def test_blocks_credit_card_dashes():
    assert should_skip_content("1234-5678-9012-3456") is True


def test_blocks_ssn():
    assert should_skip_content("SSN: 123-45-6789") is True


# ---------------------------------------------------------------------------
# Sensitive app name blocking
# ---------------------------------------------------------------------------

def test_blocks_keepass_app():
    assert should_skip_content("some content", app_name="KeePass") is True


def test_blocks_bitwarden_app():
    assert should_skip_content("hello world", app_name="Bitwarden") is True


def test_blocks_lastpass_app():
    assert should_skip_content("text", app_name="LastPass") is True


def test_blocks_1password_app():
    assert should_skip_content("text", app_name="1Password") is True


# ---------------------------------------------------------------------------
# Private browsing window title blocking
# ---------------------------------------------------------------------------

def test_blocks_incognito_title():
    assert should_skip_content("search query", window_title="New Tab - Incognito") is True


def test_blocks_private_browsing_title():
    assert should_skip_content("text", window_title="Private Browsing") is True


def test_blocks_inprivate_title():
    assert should_skip_content("text", window_title="InPrivate - Microsoft Edge") is True


# ---------------------------------------------------------------------------
# Clean content passes
# ---------------------------------------------------------------------------

def test_clean_content_passes():
    assert should_skip_content("I was working on a Python script today") is False


def test_clean_content_with_normal_app():
    assert should_skip_content("readme text", app_name="VSCode", window_title="main.py") is False


def test_empty_content_passes():
    assert should_skip_content("") is False
