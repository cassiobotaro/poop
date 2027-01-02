import ast

import pytest

from poop.errors import ValidationError
from poop.interpreter import Interpreter
from poop.validators.no_import import NoImportValidator


def test_import_raises_validation_error() -> None:
    tree = ast.parse("import ast")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def test_import_from_raises_validation_error() -> None:
    tree = ast.parse("from ast import parse")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def test_import_as_alias_raises() -> None:
    tree = ast.parse("import json as j")
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


def _refusal(source: str) -> str:
    (error,) = NoImportValidator().collect(ast.parse(source))
    return error.message


@pytest.mark.parametrize("source", ["import ast", "from ast import parse"])
def test_the_sentence_names_the_module_and_shows_one_in_scope(source: str) -> None:
    # Not "POOP is the language, not the library": POOP mirrors much of the
    # library, in a closed list (ADR 286, ADR 292). It lists no names: there are
    # over a hundred (ADR 343).
    assert _refusal(source) == (
        "import is forbidden — ast is not a module POOP mirrors; "
        "the ones it mirrors are already in scope, as in Json.dumps([1, 2])"
    )


def test_a_relative_import_from_a_package_is_named_with_its_dots() -> None:
    assert _refusal("from ..pkg import helpers").startswith(
        "import is forbidden — ..pkg is not a module POOP mirrors;"
    )


@pytest.mark.parametrize(
    "source",
    ["lazy import json", "lazy from ast import parse"],
    ids=["lazy_import", "lazy_import_from"],
)
def test_lazy_import_is_the_same_ban(source: str) -> None:
    # Python 3.15's `lazy` (PEP 810) is a flag on the same two nodes, not a
    # node of its own, so the ban needs no new case — this pins that.
    tree = ast.parse(source)
    with pytest.raises(ValidationError, match="import is forbidden"):
        NoImportValidator().validate(tree)


@pytest.mark.parametrize(
    "source",
    [
        "import math",
        "from math import sqrt",
        "import ast, math",
        "from math.integer import gcd",
    ],
)
def test_importing_math_names_math(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — math is already in scope as Math, as in Math.sqrt(2)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import random",
        "from random import choice",
        "import ast, random",
        "import random as r",
    ],
)
def test_importing_random_names_random(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — random is already in scope as Random, "
        "as in Random.randint(1, 6)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import statistics",
        "from statistics import mean",
        "import ast, statistics",
    ],
)
def test_importing_statistics_names_statistics(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — statistics is already in scope as Statistics, "
        "as in Statistics.mean([1, 2, 3])"
    )


@pytest.mark.parametrize(
    "source",
    ["import json", "from json import loads", "import ast, json", "import json as j"],
)
def test_importing_json_names_json(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — json is already in scope as Json, "
        "as in Json.dumps([1, 2])"
    )


@pytest.mark.parametrize(
    "source",
    ["import re", "from re import sub", "import ast, re", "import re as regex"],
)
def test_importing_re_names_re(source: str) -> None:
    assert _refusal(source) == (
        'import is forbidden — re is already in scope as Re, as in Re.search("a+", "baa")'
    )


@pytest.mark.parametrize(
    "source",
    ["import decimal", "from decimal import Decimal, getcontext"],
)
def test_importing_decimal_names_decimal(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — decimal is already in scope as Decimal, "
        'as in Decimal("1.10")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import textwrap",
        "from textwrap import fill",
        "import ast, textwrap",
    ],
)
def test_importing_textwrap_names_textwrap(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — textwrap is already in scope as Textwrap, "
        'as in Textwrap.fill("some text", width=40)'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import string",
        "from string import Template",
        "import ast, string",
    ],
)
def test_importing_string_names_string(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — string is already in scope as String, "
        'as in String.capwords("hello world")'
    )


@pytest.mark.parametrize(
    "source", ["import fractions", "from fractions import Fraction"]
)
def test_importing_fractions_names_fraction(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — fractions is already in scope as Fraction, "
        "as in Fraction(3, 4)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import enum",
        "from enum import Enum",
        "import ast, enum",
    ],
)
def test_importing_enum_names_the_enum_names(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — enum is already in scope as Enum, IntEnum, "
        "StrEnum, Flag, IntFlag and auto, as in class Color(Enum)"
    )


@pytest.mark.parametrize(
    "source",
    ["import heapq", "from heapq import heappush, heappop", "import ast, heapq"],
)
def test_importing_heapq_names_heapq(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — heapq is already in scope as Heapq, "
        "as in Heapq.nsmallest(2, [3, 1, 2])"
    )


@pytest.mark.parametrize(
    "source",
    ["import itertools", "from itertools import chain"],
)
def test_importing_itertools_names_itertools(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — itertools is already in scope as Itertools, "
        "as in Itertools.count(1)"
    )


@pytest.mark.parametrize(
    "source",
    ["import bisect", "from bisect import insort", "import ast, bisect"],
)
def test_importing_bisect_names_bisect(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — bisect is already in scope as Bisect, "
        "as in Bisect.bisect([1, 3, 5], 4)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import datetime",
        "from datetime import date",
        "from datetime import datetime, timedelta",
        "import datetime as dt",
    ],
)
def test_importing_datetime_names_its_types(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — datetime's types are already in scope as Date, "
        "Time, DateTime, TimeDelta and TimeZone, as in Date.today()"
    )


@pytest.mark.parametrize(
    "source",
    ["import time", "from time import sleep, perf_counter", "import time as t"],
)
def test_importing_time_names_time(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — time is already in scope as Time, as in Time.sleep(1)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import secrets",
        "from secrets import token_hex",
        "import ast, secrets",
    ],
)
def test_importing_secrets_names_secrets(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — secrets is already in scope as Secrets, "
        "as in Secrets.token_hex(16)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import collections",
        "from collections import Counter",
        "import collections.abc",
    ],
)
def test_importing_collections_names_the_collections_names(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — collections is already in scope as Counter, "
        "deque, defaultdict, OrderedDict, namedtuple and ChainMap, "
        'as in Counter("abracadabra")'
    )


@pytest.mark.parametrize(
    "source",
    ["import base64", "from base64 import b64encode", "import ast, base64"],
)
def test_importing_base64_names_base64(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — base64 is already in scope as Base64, "
        'as in Base64.b64encode(b"hi")'
    )


@pytest.mark.parametrize(
    "source",
    ["import hashlib", "from hashlib import sha256", "import hashlib as h"],
)
def test_importing_hashlib_names_hashlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — hashlib is already in scope as Hashlib, "
        'as in Hashlib.sha256(b"poop")'
    )


@pytest.mark.parametrize(
    "source",
    ["import uuid", "from uuid import uuid4", "import uuid as u"],
)
def test_importing_uuid_names_uuid(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — uuid is already in scope as Uuid, as in Uuid.uuid4()"
    )


@pytest.mark.parametrize(
    "source",
    ["import fnmatch", "from fnmatch import filter", "import ast, fnmatch"],
)
def test_importing_fnmatch_names_fnmatch(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — fnmatch is already in scope as Fnmatch, "
        'as in Fnmatch.fnmatch("poop.py", "*.py")'
    )


@pytest.mark.parametrize(
    "source",
    ["import glob", "from glob import glob", "import ast, glob"],
)
def test_importing_glob_names_glob(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — glob is already in scope as Glob, "
        'as in Glob.glob("*.txt")'
    )


@pytest.mark.parametrize(
    "source",
    ["import zlib", "from zlib import compress", "import ast, zlib"],
)
def test_importing_zlib_names_zlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — zlib is already in scope as Zlib, "
        'as in Zlib.compress(b"data")'
    )


@pytest.mark.parametrize(
    "source",
    ["import dataclasses", "from dataclasses import dataclass, field"],
)
def test_importing_dataclasses_names_dataclass(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — dataclasses is already in scope as dataclass, "
        "field, KW_ONLY, InitVar and Dataclasses, as in @dataclass over "
        "class Point(Object)"
    )


@pytest.mark.parametrize(
    "source",
    ["import operator", "from operator import itemgetter", "import ast, operator"],
)
def test_importing_operator_names_operator(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — operator is already in scope as Operator, "
        "as in Operator.add(1, 2)"
    )


@pytest.mark.parametrize(
    "source",
    ["import colorsys", "from colorsys import rgb_to_hsv", "import ast, colorsys"],
)
def test_importing_colorsys_names_colorsys(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — colorsys is already in scope as Colorsys, "
        "as in Colorsys.rgb_to_hsv(1.0, 0.5, 0.0)"
    )


@pytest.mark.parametrize(
    "source",
    ["import calendar", "from calendar import isleap", "import ast, calendar"],
)
def test_importing_calendar_names_calendar(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — calendar is already in scope as Calendar, "
        "as in Calendar.isleap(2028)"
    )


@pytest.mark.parametrize(
    "source",
    ["import unicodedata", "from unicodedata import name", "import ast, unicodedata"],
)
def test_importing_unicodedata_names_unicodedata(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — unicodedata is already in scope as Unicodedata, "
        'as in Unicodedata.name("é")'
    )


@pytest.mark.parametrize(
    "source",
    ["import difflib", "from difflib import ndiff", "import ast, difflib"],
)
def test_importing_difflib_names_difflib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — difflib is already in scope as Difflib, "
        'as in Difflib.get_close_matches("appel", ["apple", "ape"])'
    )


@pytest.mark.parametrize(
    "source",
    ["import asyncio", "from asyncio import Queue"],
)
def test_importing_asyncio_names_async(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — asyncio is already in scope as Async, "
        "as in Async.run(obj.main())"
    )


@pytest.mark.parametrize(
    "source",
    ["import zoneinfo", "from zoneinfo import ZoneInfo", "import zoneinfo as zi"],
)
def test_importing_zoneinfo_names_zoneinfo(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — zoneinfo is already in scope as ZoneInfo, "
        'as in ZoneInfo("America/Sao_Paulo")'
    )


@pytest.mark.parametrize(
    "source",
    ["import gzip", "from gzip import compress", "import ast, gzip"],
)
def test_importing_gzip_names_gzip(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — gzip is already in scope as Gzip, "
        'as in Gzip.compress(b"data")'
    )


@pytest.mark.parametrize(
    "source",
    ["import tomllib", "from tomllib import compress", "import ast, tomllib"],
)
def test_importing_tomllib_names_tomllib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — tomllib is already in scope as Tomllib, "
        "as in Tomllib.loads('a = 1')"
    )


@pytest.mark.parametrize(
    "source",
    ["import functools", "from functools import reduce", "import ast, functools"],
)
def test_importing_functools_names_functools(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — functools is already in scope as Functools, "
        "as in Functools.reduce(lambda a, b: a + b, [1, 2, 3])"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import xml.etree.ElementTree as ET",
        "from xml.etree import ElementTree",
        "from xml.etree.ElementTree import fromstring",
        "import xml",
    ],
)
def test_importing_xml_names_elementtree(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — xml.etree.ElementTree is already in scope as "
        'ElementTree, as in ElementTree.fromstring("<a/>")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import email",
        "from email.message import EmailMessage",
        "import email.utils",
        "from email import policy",
    ],
)
def test_importing_email_names_email(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — email is already in scope as Email, "
        "as in Email.message_from_string(text)"
    )


@pytest.mark.parametrize(
    "source",
    ["import logging", "from logging import getLogger", "import logging.handlers"],
)
def test_importing_logging_names_logging(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — logging is already in scope as Logging, "
        'as in Logging.getLogger("app")'
    )


@pytest.mark.parametrize(
    "source",
    ["import sqlite3", "from sqlite3 import connect", "import ast, sqlite3"],
)
def test_importing_sqlite3_names_sqlite3(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — sqlite3 is already in scope as Sqlite3, "
        'as in Sqlite3.connect(":memory:")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import html",
        "from html import escape",
        "import html.parser",
    ],
)
def test_importing_html_names_html(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — html is already in scope as Html, "
        'as in Html.escape("<b>")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import shlex",
        "from shlex import split",
        "import ast, shlex",
    ],
)
def test_importing_shlex_names_shlex(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — shlex is already in scope as Shlex, "
        "as in Shlex.split(\"cp 'my file' dest\")"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import graphlib",
        "from graphlib import TopologicalSorter",
        "import ast, graphlib",
    ],
)
def test_importing_graphlib_names_graphlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — graphlib is already in scope as Graphlib, "
        'as in Graphlib.TopologicalSorter({"b": ["a"]})'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import pprint",
        "from pprint import pformat",
        "import ast, pprint",
    ],
)
def test_importing_pprint_names_pprint(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — pprint is already in scope as Pprint, "
        "as in Pprint.pprint(data, width=40)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import http",
        "from http import HTTPStatus",
        "import http.client",
        "import ast, http",
    ],
)
def test_importing_http_names_http(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — http is already in scope as Http, HTTPStatus and "
        'HTTPMethod, as in Http.client.HTTPConnection("example.com")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import urllib",
        "import urllib.parse",
        "from urllib.parse import urlparse",
        "import ast, urllib",
    ],
)
def test_importing_urllib_names_urllib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — urllib is already in scope as Urllib, "
        'as in Urllib.parse.quote("a b")'
    )


@pytest.mark.parametrize(
    "source",
    ["import argparse", "from argparse import ArgumentParser", "import ast, argparse"],
)
def test_importing_argparse_names_argparse(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — argparse is already in scope as Argparse, "
        'as in Argparse.ArgumentParser(prog="app")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import struct",
        "from struct import pack",
        "import ast, struct",
    ],
)
def test_importing_struct_names_struct(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — struct is already in scope as Struct, "
        'as in Struct.pack(">I", 1)'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import array",
        "from array import array",
        "import ast, array",
    ],
)
def test_importing_array_names_array(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — array is already in scope as Array, "
        'as in Array("i", [1, 2])'
    )


@pytest.mark.parametrize(
    "source",
    ["import cmath", "from cmath import x", "import ast, cmath"],
)
def test_importing_cmath_names_cmath(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — cmath is already in scope as Cmath, as in Cmath.sqrt(-1)"
    )


@pytest.mark.parametrize(
    "source",
    ["import copy", "from copy import x", "import ast, copy"],
)
def test_importing_copy_names_copy(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — copy is already in scope as Copy, "
        "as in Copy.deepcopy(xs)"
    )


@pytest.mark.parametrize(
    "source",
    ["import binascii", "from binascii import x", "import ast, binascii"],
)
def test_importing_binascii_names_binascii(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — binascii is already in scope as Binascii, "
        'as in Binascii.hexlify(b"hi")'
    )


@pytest.mark.parametrize(
    "source",
    ["import mimetypes", "from mimetypes import x", "import ast, mimetypes"],
)
def test_importing_mimetypes_names_mimetypes(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — mimetypes is already in scope as Mimetypes, "
        'as in Mimetypes.guess_type("page.html")'
    )


@pytest.mark.parametrize(
    "source",
    ["import bz2", "from bz2 import x", "import ast, bz2"],
)
def test_importing_bz2_names_bz2(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — bz2 is already in scope as Bz2, "
        'as in Bz2.compress(b"data")'
    )


@pytest.mark.parametrize(
    "source",
    ["import lzma", "from lzma import x", "import ast, lzma"],
)
def test_importing_lzma_names_lzma(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — lzma is already in scope as Lzma, "
        'as in Lzma.compress(b"data")'
    )


@pytest.mark.parametrize(
    "source",
    ["import tempfile", "from tempfile import x", "import ast, tempfile"],
)
def test_importing_tempfile_names_tempfile(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — tempfile is already in scope as Tempfile, "
        "as in Tempfile.TemporaryFile()"
    )


@pytest.mark.parametrize(
    "source",
    ["import shutil", "from shutil import x", "import ast, shutil"],
)
def test_importing_shutil_names_shutil(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — shutil is already in scope as Shutil, "
        'as in Shutil.copy("a.txt", "b.txt")'
    )


@pytest.mark.parametrize(
    "source",
    ["import zipfile", "from zipfile import x", "import ast, zipfile"],
)
def test_importing_zipfile_names_zipfile(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — zipfile is already in scope as Zipfile, "
        'as in Zipfile.ZipFile("a.zip")'
    )


@pytest.mark.parametrize(
    "source",
    ["import tarfile", "from tarfile import x", "import ast, tarfile"],
)
def test_importing_tarfile_names_tarfile(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — tarfile is already in scope as Tarfile, "
        'as in Tarfile.open("a.tar.gz")'
    )


@pytest.mark.parametrize(
    "source",
    ["import configparser", "from configparser import x", "import ast, configparser"],
)
def test_importing_configparser_names_configparser(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — configparser is already in scope as Configparser, "
        "as in Configparser.ConfigParser()"
    )


@pytest.mark.parametrize(
    "source",
    ["import contextlib", "from contextlib import x", "import ast, contextlib"],
)
def test_importing_contextlib_names_contextlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — contextlib is already in scope as Contextlib, "
        "as in Contextlib.suppress(KeyError)"
    )


@pytest.mark.parametrize(
    "source",
    ["import io", "from io import x", "import ast, io"],
)
def test_importing_io_names_io(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — io is already in scope as Io, as in Io.StringIO()"
    )


@pytest.mark.parametrize(
    "source",
    ["import filecmp", "from filecmp import x", "import ast, filecmp"],
)
def test_importing_filecmp_names_filecmp(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — filecmp is already in scope as Filecmp, "
        'as in Filecmp.cmp("a.txt", "b.txt")'
    )


@pytest.mark.parametrize(
    "source",
    ["import quopri", "from quopri import x", "import ast, quopri"],
)
def test_importing_quopri_names_quopri(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — quopri is already in scope as Quopri, "
        'as in Quopri.encodestring(b"a=b")'
    )


@pytest.mark.parametrize(
    "source",
    ["import reprlib", "from reprlib import x", "import ast, reprlib"],
)
def test_importing_reprlib_names_reprlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — reprlib is already in scope as Reprlib, "
        "as in Reprlib.repr(xs)"
    )


@pytest.mark.parametrize(
    "source",
    ["import plistlib", "from plistlib import x", "import ast, plistlib"],
)
def test_importing_plistlib_names_plistlib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — plistlib is already in scope as Plistlib, "
        "as in Plistlib.loads(data)"
    )


@pytest.mark.parametrize(
    "source",
    ["import dbm", "from dbm import x", "import ast, dbm"],
)
def test_importing_dbm_names_dbm(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — dbm is already in scope as Dbm, "
        'as in Dbm.open("cache", "c")'
    )


@pytest.mark.parametrize(
    "source",
    ["import locale", "from locale import x", "import ast, locale"],
)
def test_importing_locale_names_locale(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — locale is already in scope as Locale, "
        'as in Locale.setlocale(Locale.LC_ALL, "")'
    )


@pytest.mark.parametrize(
    "source",
    ["import gettext", "from gettext import x", "import ast, gettext"],
)
def test_importing_gettext_names_gettext(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — gettext is already in scope as Gettext, "
        'as in Gettext.translation("app", "locale")'
    )


@pytest.mark.parametrize(
    "source",
    ["import codecs", "from codecs import x", "import ast, codecs"],
)
def test_importing_codecs_names_codecs(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — codecs is already in scope as Codecs, "
        'as in Codecs.encode("olá", "utf-8")'
    )


@pytest.mark.parametrize(
    "source",
    ["import pickle", "from pickle import x", "import ast, pickle"],
)
def test_importing_pickle_names_pickle(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — pickle is already in scope as Pickle, "
        "as in Pickle.dumps(xs)"
    )


@pytest.mark.parametrize(
    "source",
    ["import shelve", "from shelve import x", "import ast, shelve"],
)
def test_importing_shelve_names_shelve(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — shelve is already in scope as Shelve, "
        'as in Shelve.open("cache")'
    )


@pytest.mark.parametrize(
    "source",
    ["import poplib", "from poplib import x", "import ast, poplib"],
)
def test_importing_poplib_names_poplib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — poplib is already in scope as Poplib, "
        'as in Poplib.POP3("mail.example.com")'
    )


@pytest.mark.parametrize(
    "source",
    ["import smtplib", "from smtplib import x", "import ast, smtplib"],
)
def test_importing_smtplib_names_smtplib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — smtplib is already in scope as Smtplib, "
        'as in Smtplib.SMTP("mail.example.com")'
    )


@pytest.mark.parametrize(
    "source",
    ["import imaplib", "from imaplib import x", "import ast, imaplib"],
)
def test_importing_imaplib_names_imaplib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — imaplib is already in scope as Imaplib, "
        'as in Imaplib.IMAP4("mail.example.com")'
    )


@pytest.mark.parametrize(
    "source",
    ["import ftplib", "from ftplib import x", "import ast, ftplib"],
)
def test_importing_ftplib_names_ftplib(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — ftplib is already in scope as Ftplib, "
        'as in Ftplib.FTP("ftp.example.com")'
    )


@pytest.mark.parametrize(
    "source",
    ["import socketserver", "from socketserver import x", "import ast, socketserver"],
)
def test_importing_socketserver_names_socketserver(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — socketserver is already in scope as Socketserver, "
        "as in class Echo(Socketserver.StreamRequestHandler)"
    )


@pytest.mark.parametrize(
    "source",
    ["import xmlrpc", "from xmlrpc import x", "import ast, xmlrpc"],
)
def test_importing_xmlrpc_names_xmlrpc(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — xmlrpc is already in scope as Xmlrpc, "
        'as in Xmlrpc.client.ServerProxy("http://localhost:8000")'
    )


@pytest.mark.parametrize(
    "source",
    ["import stat", "from stat import S_ISDIR", "import ast, stat"],
)
def test_importing_stat_names_stat(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — stat is already in scope as Stat, "
        'as in Stat.filemode(Path("a.txt").stat().st_mode)'
    )


@pytest.mark.parametrize(
    "source",
    ["import getpass", "from getpass import getuser", "import ast, getpass"],
)
def test_importing_getpass_names_getpass(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — getpass is already in scope as Getpass, "
        "as in Getpass.getuser()"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import contextvars",
        "from contextvars import ContextVar",
        "import ast, contextvars",
    ],
)
def test_importing_contextvars_names_contextvars(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — contextvars is already in scope as Contextvars, "
        'as in Contextvars.ContextVar("user")'
    )


@pytest.mark.parametrize(
    "source",
    ["import hmac", "from hmac import new", "import ast, hmac"],
)
def test_importing_hmac_names_hmac(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — hmac is already in scope as Hmac, "
        'as in Hmac.new(b"key", b"msg", "sha256")'
    )


@pytest.mark.parametrize(
    "source",
    ["import netrc", "from netrc import netrc", "import ast, netrc"],
)
def test_importing_netrc_names_netrc(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — netrc is already in scope as Netrc, "
        'as in Netrc.netrc().authenticators("example.com")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import compression.zstd",
        "from compression.zstd import compress",
        "from compression import zstd",
        "import ast, compression.zstd",
    ],
)
def test_importing_compression_zstd_names_zstd(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — compression.zstd is already in scope as Zstd, "
        'as in Zstd.compress(b"data")'
    )


@pytest.mark.parametrize(
    "source",
    ["import compression", "import compression.gzip", "from compression import gzip"],
)
def test_the_rest_of_compression_is_not_mirrored(source: str) -> None:
    assert _refusal(source).startswith("import is forbidden — compression")
    assert "is not a module POOP mirrors" in _refusal(source)


@pytest.mark.parametrize(
    "source",
    ["import errno", "from errno import ENOENT", "import ast, errno"],
)
def test_importing_errno_names_errno(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — errno is already in scope as Errno, as in Errno.ENOENT"
    )


@pytest.mark.parametrize(
    "source",
    ["import keyword", "from keyword import kwlist", "import ast, keyword"],
)
def test_importing_keyword_names_keyword(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — keyword is already in scope as Keyword, "
        'as in Keyword.iskeyword("class")'
    )


@pytest.mark.parametrize(
    "source",
    ["import ipaddress", "from ipaddress import ip_address", "import ast, ipaddress"],
)
def test_importing_ipaddress_names_ipaddress(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — ipaddress is already in scope as Ipaddress, "
        'as in Ipaddress.ip_address("192.0.2.1")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import sched",
        "from sched import scheduler",
        "import ast, sched",
    ],
)
def test_importing_sched_names_sched(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — sched is already in scope as Sched, "
        "as in Sched.scheduler()"
    )


@pytest.mark.parametrize(
    "source",
    ["import mailbox", "from mailbox import x", "import ast, mailbox"],
)
def test_importing_mailbox_names_mailbox(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — mailbox is already in scope as Mailbox, "
        'as in Mailbox.mbox("inbox")'
    )


@pytest.mark.parametrize(
    "source",
    ["import wave", "from wave import x", "import ast, wave"],
)
def test_importing_wave_names_wave(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — wave is already in scope as Wave, "
        'as in Wave.open("tone.wav")'
    )


@pytest.mark.parametrize(
    "source",
    ["import platform", "from platform import system", "import ast, platform"],
)
def test_importing_platform_names_platform(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — platform is already in scope as Platform, "
        "as in Platform.system()"
    )


@pytest.mark.parametrize(
    "source",
    ["import traceback", "from traceback import format_exc", "import ast, traceback"],
)
def test_importing_traceback_names_traceback(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — traceback is already in scope as Traceback, "
        "as in Traceback.format_exc()"
    )


@pytest.mark.parametrize(
    "source",
    ["import ssl", "from ssl import x", "import ast, ssl"],
)
def test_importing_ssl_names_ssl(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — ssl is already in scope as Ssl, "
        "as in Ssl.create_default_context()"
    )


@pytest.mark.parametrize(
    "source",
    ["import warnings", "from warnings import warn", "import ast, warnings"],
)
def test_importing_warnings_names_warnings(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — warnings is already in scope as Warnings, "
        'as in Warnings.warn("careful")'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import timeit",
        "from timeit import Timer",
        "import ast, timeit",
    ],
)
def test_importing_timeit_names_timeit(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — timeit is already in scope as Timeit, "
        "as in Timeit.timeit(lambda: 2 ** 10, number=1000)"
    )


@pytest.mark.parametrize(
    "source",
    ["import subprocess", "from subprocess import run", "import ast, subprocess"],
)
def test_importing_subprocess_names_subprocess(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — subprocess is already in scope as Subprocess, "
        'as in Subprocess.run(["ls", "-l"])'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import os",
        "from os import getcwd",
        "import os.path",
        "from os.path import join",
    ],
)
def test_importing_os_names_os(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — os is already in scope as Os, as in Os.getcwd()"
    )


@pytest.mark.parametrize(
    "source",
    ["import unittest", "from unittest import TestCase", "import unittest.mock"],
)
def test_importing_unittest_names_unittest(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — unittest is already in scope as Unittest, "
        "as in class TestSum(Unittest.TestCase)"
    )


@pytest.mark.parametrize(
    "source", ["import cmd", "from cmd import Cmd", "import readline, cmd"]
)
def test_importing_cmd_names_cmd(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — cmd is already in scope as Cmd, "
        "as in class Shell(Cmd.Cmd)"
    )


@pytest.mark.parametrize(
    "source",
    ["import stringprep", "from stringprep import *", "import ast, stringprep"],
)
def test_importing_stringprep_names_stringprep(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — stringprep is already in scope as Stringprep, "
        'as in Stringprep.in_table_c11(" ")'
    )


@pytest.mark.parametrize(
    "source",
    ["import pickletools", "from pickletools import *", "import ast, pickletools"],
)
def test_importing_pickletools_names_pickletools(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — pickletools is already in scope as Pickletools, "
        "as in Pickletools.dis(Pickle.dumps(xs))"
    )


@pytest.mark.parametrize(
    "source", ["import linecache", "from linecache import *", "import ast, linecache"]
)
def test_importing_linecache_names_linecache(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — linecache is already in scope as Linecache, "
        'as in Linecache.getline("notes.txt", 1)'
    )


@pytest.mark.parametrize(
    "source", ["import queue", "from queue import *", "import ast, queue"]
)
def test_importing_queue_names_queue(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — queue is already in scope as Queue, as in Queue.Queue()"
    )


@pytest.mark.parametrize(
    "source", ["import atexit", "from atexit import *", "import ast, atexit"]
)
def test_importing_atexit_names_atexit(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — atexit is already in scope as Atexit, "
        'as in Atexit.register(lambda: "bye".print())'
    )


@pytest.mark.parametrize(
    "source",
    ["import webbrowser", "from webbrowser import *", "import ast, webbrowser"],
)
def test_importing_webbrowser_names_webbrowser(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — webbrowser is already in scope as Webbrowser, "
        'as in Webbrowser.open("https://python.org")'
    )


@pytest.mark.parametrize(
    "source", ["import mmap", "from mmap import *", "import ast, mmap"]
)
def test_importing_mmap_names_mmap(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — mmap is already in scope as Mmap, "
        'as in Mmap.mmap(Path("data.bin").open("r+b"), 0)'
    )


@pytest.mark.parametrize(
    "source", ["import threading", "from threading import *", "import ast, threading"]
)
def test_importing_threading_names_threading(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — threading is already in scope as Threading, "
        'as in Threading.Thread(target=lambda: "hi".print()).start()'
    )


@pytest.mark.parametrize(
    "source", ["import signal", "from signal import *", "import signal, ast"]
)
def test_importing_signal_names_signal(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — signal is already in scope as Signal, "
        'as in Signal.signal(Signal.SIGTERM, lambda signum, frame: "bye".print())'
    )


@pytest.mark.parametrize(
    "source",
    [
        "import multiprocessing",
        "from multiprocessing import *",
        "import ast, multiprocessing",
    ],
)
def test_importing_multiprocessing_names_multiprocessing(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — multiprocessing is already in scope as Multiprocessing, "
        'as in Multiprocessing.get_context("fork").Process(target=lambda: "hi".print()).start()'
    )


@pytest.mark.parametrize(
    "source", ["import sys", "from sys import argv", "import sys, ast"]
)
def test_importing_sys_names_sys(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — sys is already in scope as Sys, "
        'as in Sys.stderr.write("oops\\n")'
    )


@pytest.mark.parametrize(
    "source", ["import socket", "from socket import x", "import socket, ast"]
)
def test_importing_socket_names_socket(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — socket is already in scope as Socket, "
        'as in Socket.create_connection(("example.com", 80))'
    )


@pytest.mark.parametrize(
    "source", ["import select", "from select import x", "import select, ast"]
)
def test_importing_select_names_select(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — select is already in scope as Select, "
        "as in Select.select([sock], [], [], 1.0)"
    )


@pytest.mark.parametrize(
    "source",
    [
        "import concurrent.futures",
        "from concurrent.futures import ThreadPoolExecutor",
        "import concurrent, ast",
    ],
)
def test_importing_concurrent_names_concurrent(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — concurrent is already in scope as Concurrent, "
        "as in Concurrent.futures.ThreadPoolExecutor()"
    )


@pytest.mark.parametrize(
    "source", ["import weakref", "from weakref import x", "import weakref, ast"]
)
def test_importing_weakref_names_weakref(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — weakref is already in scope as Weakref, "
        "as in Weakref.ref(obj)"
    )


@pytest.mark.parametrize(
    "source", ["import fileinput", "from fileinput import x", "import fileinput, ast"]
)
def test_importing_fileinput_names_fileinput(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — fileinput is already in scope as Fileinput, "
        'as in Fileinput.input("notes.txt")'
    )


@pytest.mark.parametrize(
    "source", ["import selectors", "from selectors import x", "import selectors, ast"]
)
def test_importing_selectors_names_selectors(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — selectors is already in scope as Selectors, "
        "as in Selectors.DefaultSelector()"
    )


@pytest.mark.parametrize(
    "source", ["import pwd", "from pwd import x", "import pwd, ast"]
)
def test_importing_pwd_names_pwd(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — pwd is already in scope as Pwd, "
        'as in Pwd.getpwnam("root")'
    )


@pytest.mark.parametrize(
    "source", ["import grp", "from grp import x", "import grp, ast"]
)
def test_importing_grp_names_grp(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — grp is already in scope as Grp, "
        'as in Grp.getgrnam("root")'
    )


@pytest.mark.parametrize(
    "source", ["import termios", "from termios import ECHO", "import termios, ast"]
)
def test_importing_termios_names_termios(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — termios is already in scope as Termios, "
        "as in Termios.tcgetattr(Sys.stdin)"
    )


@pytest.mark.parametrize(
    "source", ["import tty", "from tty import setraw", "import tty, ast"]
)
def test_importing_tty_names_tty(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — tty is already in scope as Tty, "
        "as in Tty.setcbreak(Sys.stdin)"
    )


@pytest.mark.parametrize(
    "source",
    ["import types", "from types import SimpleNamespace", "import types, ast"],
)
def test_importing_types_names_simplenamespace(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — types.SimpleNamespace is already in scope as "
        "SimpleNamespace, as in SimpleNamespace(x=1)"
    )


@pytest.mark.parametrize("source", ["import abc", "from abc import ABC"])
def test_importing_abc_names_abc(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — abc is already in scope as Abc, "
        "as in class Shape(Abc.ABC)"
    )


@pytest.mark.parametrize(
    "source",
    ["from . import helpers", "from .. import json", "from . import helpers as h"],
    ids=["sibling", "parent_naming_a_mirror", "alias"],
)
def test_a_relative_import_gets_the_general_sentence(source: str) -> None:
    # A relative import names no module, so no mirrored one is suggested, even
    # when the alias spells one.
    dots = source.split()[1]
    assert _refusal(source) == _refusal("import ast").replace(" ast ", f" {dots} ")
    with pytest.raises(ValidationError, match="is not a module POOP mirrors"):
        Interpreter().run_source(source)


@pytest.mark.parametrize("source", ["import typing", "from typing import Optional"])
def test_importing_typing_names_typing(source: str) -> None:
    assert _refusal(source) == (
        "import is forbidden — typing is already in scope as Typing, "
        "as in count: Typing.Optional[int] = None"
    )
