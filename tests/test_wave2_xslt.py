"""Tests for the wave-2 Java-free XSLT -> XSL-FO -> PDF binding."""

from __future__ import annotations

import hashlib
import json

import pytest

import arrolio

XML = '<?xml version="1.0"?><doc><title>Python XSLT</title></doc>'

XSL = """<?xml version="1.0"?>
<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
  xmlns:java="http://xml.apache.org/xalan/java">
  <xsl:param name="banner"/>
  <xsl:template match="/doc">
    <fo:root xmlns:fo="http://www.w3.org/1999/XSL/Format">
      <fo:layout-master-set>
        <fo:simple-page-master master-name="A4" page-width="210mm"
            page-height="297mm" margin="20mm">
          <fo:region-body/>
        </fo:simple-page-master>
      </fo:layout-master-set>
      <fo:page-sequence master-reference="A4">
        <fo:flow flow-name="xsl-region-body">
          <fo:block font-family="Times-Roman" font-size="11pt">
            <xsl:value-of select="java:toUpperCase(/doc/title)"/>: <xsl:value-of select="$banner"/>
          </fo:block>
        </fo:flow>
      </fo:page-sequence>
    </fo:root>
  </xsl:template>
</xsl:stylesheet>
"""


def test_xslt_transform_renders_pdf_with_params() -> None:
    fo = arrolio.xslt_transform(XML, XSL, params={"banner": "from XSLT"})
    assert "PYTHON XSLT" in fo
    assert "from XSLT" in fo
    pdf = arrolio.render_xslt_pdf(
        XML,
        XSL,
        params={"banner": "from XSLT"},
        metadata=arrolio.Metadata(title="Python XSLT", lang="en"),
    )
    assert pdf.startswith(b"%PDF-")
    assert arrolio.render_xslt_pdf(
        XML,
        XSL,
        params={"banner": "from XSLT"},
        metadata=arrolio.Metadata(title="Python XSLT", lang="en"),
    ) == pdf
    report = json.loads(
        arrolio.render_xslt_pdf_report(
            XML,
            XSL,
            params={"banner": "from XSLT"},
            metadata=arrolio.Metadata(title="Python XSLT", lang="en"),
        )
    )
    assert report["pages"] == 1
    assert report["profile"] == "pdf"
    assert report["pdf_sha256"] == hashlib.sha256(pdf).hexdigest()


def test_xslt_reports_typed_errors() -> None:
    with pytest.raises(arrolio.ArrolioError, match="XSLT"):
        arrolio.xslt_transform(XML, "<not-a-stylesheet>")
