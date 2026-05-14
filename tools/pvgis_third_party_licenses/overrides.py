"""Manual license file URLs and texts when pip metadata is incomplete."""

from __future__ import annotations

from typing import TypedDict

from pvgis_third_party_licenses.license_texts import APACHE_2_0, BSD_3_CLAUSE, MIT


class LicenseOverride(TypedDict):
    license_file: str
    license_text: str


MANUAL_LICENSE_OVERRIDES: dict[str, LicenseOverride] = {
    "flatbuffers": {
        "license_file": "https://raw.githubusercontent.com/google/flatbuffers/master/LICENSE",
        "license_text": APACHE_2_0,
    },
    "jsbeautifier": {
        "license_file": "https://raw.githubusercontent.com/beautifier/js-beautify/main/LICENSE",
        "license_text": MIT,
    },
    "loguru": {
        "license_file": "https://raw.githubusercontent.com/Delgan/loguru/master/LICENSE",
        "license_text": MIT,
    },
    "mkdocs-pagetree-plugin": {
        "license_file": "https://raw.githubusercontent.com/tombreit/mkdocs-pagetree-plugin/main/LICENSE",
        "license_text": MIT,
    },
    "nvidia-ml-py": {
        "license_file": "https://pypi.org/project/nvidia-ml-py/",
        "license_text": """Copyright (c) 2011-2025, NVIDIA Corporation. All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

- Redistributions of source code must retain the above copyright notice, this
  list of conditions and the following disclaimer.
- Redistributions in binary form must reproduce the above copyright notice,
  this list of conditions and the following disclaimer in the documentation
  and/or other materials provided with the distribution.
- Neither the name of the NVIDIA Corporation nor the names of its contributors
  may be used to endorse or promote products derived from this software
  without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
""",
    },
    "py-key-value-aio": {
        "license_file": "https://raw.githubusercontent.com/strawgate/py-key-value/main/LICENSE",
        "license_text": APACHE_2_0,
    },
    "pydantic-numpy": {
        "license_file": "https://pypi.org/project/pydantic-numpy/",
        "license_text": BSD_3_CLAUSE,
    },
    "webencodings": {
        "license_file": "https://raw.githubusercontent.com/gsnedders/python-webencodings/master/LICENSE",
        "license_text": """Copyright (c) 2012 by Simon Sapin.

Some rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are
met:

* Redistributions of source code must retain the above copyright
  notice, this list of conditions and the following disclaimer.
* Redistributions in binary form must reproduce the above
  copyright notice, this list of conditions and the following
  disclaimer in the documentation and/or other materials provided
  with the distribution.
* The names of the contributors may not be used to endorse or
  promote products derived from this software without specific
  prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
"AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL,
SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
""",
    },
}
