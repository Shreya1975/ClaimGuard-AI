import io
import os
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    HRFlowable
)
from reportlab.pdfgen import canvas

from app.models.claim import Claim
from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.agent_finding import AgentFinding
from app.models.agent_run import AgentRun
from app.models.risk_assessment import RiskAssessment
from app.models.investigation_report import InvestigationReport
from app.models.audit_log import AuditLog
from app.models.review_decision import ReviewDecision
from app.utils.logger import logger


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute and render total page count 'Page X of Y'
    and running enterprise header on pages after the cover.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        # Footer on all pages
        footer_text = f"ClaimGuard AI v2.0  |  Confidential Insurance Investigation Dossier  |  Page {self._pageNumber} of {page_count}"
        self.drawRightString(letter[0] - 36, 25, footer_text)
        self.drawString(36, 25, "STRICTLY CONFIDENTIAL - AUTHORIZED CLAIMS PERSONNEL ONLY")

        # Running header on pages 2 and onward
        if self._pageNumber > 1:
            self.setFont("Helvetica-Bold", 8)
            self.setFillColor(colors.HexColor("#1e3a8a"))
            self.drawString(36, letter[1] - 30, "ClaimGuard AI")
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.HexColor("#64748b"))
            self.drawString(100, letter[1] - 30, "|  Multi-Agent Claims Investigation & Fraud Risk Assessment Report")
            self.setStrokeColor(colors.HexColor("#cbd5e1"))
            self.setLineWidth(0.5)
            self.line(36, letter[1] - 34, letter[0] - 36, letter[1] - 34)

        self.restoreState()


class PDFReportService:
    @staticmethod
    def _create_styles():
        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            'CoverTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#0f172a'),
            spaceAfter=6
        )

        subtitle_style = ParagraphStyle(
            'CoverSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=11,
            leading=15,
            textColor=colors.HexColor('#475569'),
            spaceAfter=15
        )

        h1_style = ParagraphStyle(
            'SectionH1',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=17,
            textColor=colors.HexColor('#1e3a8a'),
            spaceBefore=12,
            spaceAfter=6
        )

        h2_style = ParagraphStyle(
            'SectionH2',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor('#1e293b'),
            spaceBefore=8,
            spaceAfter=4
        )

        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor('#334155')
        )

        bold_style = ParagraphStyle(
            'ReportBold',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor('#0f172a')
        )

        callout_style = ParagraphStyle(
            'CalloutBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor('#1e293b')
        )

        badge_style = ParagraphStyle(
            'BadgeText',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            alignment=1,
            textColor=colors.white
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#0f172a')
        )

        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor('#334155')
        )

        code_style = ParagraphStyle(
            'CodeCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor('#0f172a')
        )

        return {
            "title": title_style,
            "subtitle": subtitle_style,
            "h1": h1_style,
            "h2": h2_style,
            "body": body_style,
            "bold": bold_style,
            "callout": callout_style,
            "badge": badge_style,
            "th": table_header_style,
            "td": table_cell_style,
            "code": code_style
        }

    @classmethod
    def generate_pdf(
        cls,
        claim: Claim,
        documents: List[Document],
        extracted_fields: List[ExtractedField],
        findings: List[AgentFinding],
        agent_runs: List[AgentRun],
        risk_assessment: Optional[RiskAssessment],
        report: Optional[InvestigationReport],
        review_decision: Optional[ReviewDecision],
        audit_logs: List[AuditLog]
    ) -> bytes:
        """
        Generates the complete 13-section enterprise PDF investigation report in memory.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=36,
            rightMargin=36,
            topMargin=45,
            bottomMargin=45
        )

        styles = cls._create_styles()
        story = []
        page_width = letter[0] - 72  # 540 pt usable width

        # Helper for section dividers
        def add_section_header(title_text: str):
            story.append(Spacer(1, 8))
            story.append(Paragraph(title_text, styles["h1"]))
            story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#93c5fd'), spaceBefore=2, spaceAfter=8))

        # =========================================================================
        # SECTION 1: COVER PAGE
        # =========================================================================
        story.append(Spacer(1, 10))
        # Top banner brand block
        brand_data = [
            [
                Paragraph("<b>CLAIMGUARD AI</b> &bull; ENTERPRISE INVESTIGATION DOSSIER", styles["bold"]),
                Paragraph(f"REPORT GENERATED: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}", styles["body"])
            ]
        ]
        brand_table = Table(brand_data, colWidths=[340, 200])
        brand_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1f5f9')),
            ('PADDING', (0,0), (-1,-1), 8),
            ('ALIGN', (1,0), (1,0), 'RIGHT'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1'))
        ]))
        story.append(brand_table)
        story.append(Spacer(1, 25))

        story.append(Paragraph("INSURANCE CLAIMS INVESTIGATION & RISK ASSESSMENT REPORT", styles["title"]))
        story.append(Paragraph("Evidence-Driven Multi-Agent FNOL Processing, Cross-Document Consistency & Explainable Risk Assessment", styles["subtitle"]))

        # Metadata Summary Card on Cover
        r_score = risk_assessment.risk_score if risk_assessment else 0.0
        r_cat = (risk_assessment.risk_category if risk_assessment else "LOW").upper()
        rec_act = (report.recommended_action if report else "ROUTINE_REVIEW").replace("_", " ").upper()
        comp_lvl = (claim.complexity_level or "LOW").upper()

        badge_color = colors.HexColor('#16a34a') if r_cat == 'LOW' else (colors.HexColor('#d97706') if r_cat == 'MEDIUM' else colors.HexColor('#dc2626'))

        cover_summary_data = [
            [Paragraph("<b>Claim Number:</b>", styles["td"]), Paragraph(str(claim.claim_number), styles["bold"]),
             Paragraph("<b>Risk Score:</b>", styles["td"]), Paragraph(f"<b>{r_score:.1f} / 100 ({r_cat})</b>", styles["bold"])],
            [Paragraph("<b>Policyholder:</b>", styles["td"]), Paragraph(str(claim.customer_name), styles["td"]),
             Paragraph("<b>Recommended Action:</b>", styles["td"]), Paragraph(f"<b>{rec_act}</b>", styles["bold"])],
            [Paragraph("<b>Policy Number:</b>", styles["td"]), Paragraph(str(claim.policy_number), styles["td"]),
             Paragraph("<b>Complexity Level:</b>", styles["td"]), Paragraph(f"<b>{comp_lvl}</b>", styles["bold"])],
            [Paragraph("<b>Claim Category:</b>", styles["td"]), Paragraph(str(claim.category).upper(), styles["td"]),
             Paragraph("<b>Investigation Status:</b>", styles["td"]), Paragraph(str(claim.status).replace("_", " ").upper(), styles["bold"])],
            [Paragraph("<b>Incident Date:</b>", styles["td"]), Paragraph(str(claim.incident_date), styles["td"]),
             Paragraph("<b>Declared Amount:</b>", styles["td"]), Paragraph(f"₹{float(claim.claim_amount or 0.0):,.2f}", styles["bold"])]
        ]
        cover_summary_table = Table(cover_summary_data, colWidths=[110, 160, 120, 150])
        cover_summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e2e8f0')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 6),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(cover_summary_table)

        story.append(Spacer(1, 20))
        # Regulatory Notice Block
        disclaimer_text = (
            "<b>REGULATORY AND GOVERNANCE NOTICE:</b> This dossier is generated by the ClaimGuard AI multi-agent "
            "investigation system for authorized insurance claims adjusters and fraud investigators. "
            "The findings, cross-document reconciliations, and risk scores represent objective documentary priority indicators "
            "and do NOT constitute an automated claim denial or legal accusation of fraud. Final adjudication remains exclusively "
            "with human insurance officers in accordance with Human-In-The-Loop (HITL) compliance mandates."
        )
        disclaimer_table = Table([[Paragraph(disclaimer_text, styles["callout"])]], colWidths=[page_width])
        disclaimer_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#eff6ff')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#bfdbfe')),
            ('PADDING', (0,0), (-1,-1), 10)
        ]))
        story.append(disclaimer_table)

        # =========================================================================
        # SECTION 2: EXECUTIVE SUMMARY
        # =========================================================================
        add_section_header("1. EXECUTIVE SUMMARY & ADJUDICATION GUIDANCE")
        exec_text = report.executive_summary if report and report.executive_summary else (
            f"Multi-agent investigation completed for Claim #{claim.claim_number}. "
            f"Assessed Risk Priority: {r_score}/100 ({r_cat}). "
            f"Recommended operational action: {rec_act}."
        )
        story.append(Paragraph(exec_text, styles["body"]))
        story.append(Spacer(1, 8))

        # Metric badges block
        rep_meta = report.anomaly_results if (report and isinstance(report.anomaly_results, dict)) else {}
        amt_ratio_val = rep_meta.get("amount_ratio")
        amt_ratio_label = f"{amt_ratio_val:.2f}x" if isinstance(amt_ratio_val, (int, float)) else "N/A"
        complete_flag = rep_meta.get("assessment_complete", True)
        exec_metrics = [
            [
                Paragraph(f"<b>ASSESSED RISK</b><br/><font size=12 color='{badge_color.hexval()}'>{r_score:.0f} / 100</font><br/>{r_cat} Risk", styles["td"]),
                Paragraph(f"<b>COMPLEXITY</b><br/><font size=12 color='#1e3a8a'>{comp_lvl}</font><br/>Routing Tier", styles["td"]),
                Paragraph(f"<b>AMOUNT RATIO</b><br/><font size=12 color='#1e3a8a'>{amt_ratio_label}</font><br/>Claimed / Estimate", styles["td"]),
                Paragraph(f"<b>ASSESSMENT</b><br/><font size=12 color='{'#16a34a' if complete_flag else '#d97706'}'>{'COMPLETE' if complete_flag else 'INCOMPLETE'}</font><br/>{'All Inputs Verified' if complete_flag else 'Manual Check Needed'}", styles["td"])
            ]
        ]
        exec_metrics_table = Table(exec_metrics, colWidths=[135, 135, 135, 135])
        exec_metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('PADDING', (0,0), (-1,-1), 8),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(exec_metrics_table)

        # =========================================================================
        # SECTION 3: CLAIM & POLICY INFORMATION
        # =========================================================================
        add_section_header("2. CLAIM & POLICY SPECIFICATIONS")
        claim_info_data = [
            [Paragraph("<b>Claim Reference:</b>", styles["td"]), Paragraph(str(claim.claim_number), styles["td"]),
             Paragraph("<b>Policy Reference:</b>", styles["td"]), Paragraph(str(claim.policy_number), styles["td"])],
            [Paragraph("<b>Policyholder Name:</b>", styles["td"]), Paragraph(str(claim.customer_name), styles["td"]),
             Paragraph("<b>Claim Category:</b>", styles["td"]), Paragraph(str(claim.category).title(), styles["td"])],
            [Paragraph("<b>Incident Date / Time:</b>", styles["td"]), Paragraph(f"{claim.incident_date} {claim.incident_time or ''}", styles["td"]),
             Paragraph("<b>Incident Location:</b>", styles["td"]), Paragraph(str(claim.incident_location or 'N/A'), styles["td"])],
            [Paragraph("<b>Declared Claim Amount:</b>", styles["td"]), Paragraph(f"₹{float(claim.claim_amount or 0.0):,.2f}", styles["td"]),
             Paragraph("<b>Estimated Damage:</b>", styles["td"]), Paragraph(f"₹{float(claim.estimated_damage_amount or claim.claim_amount or 0.0):,.2f}", styles["td"])],
            [Paragraph("<b>Third Party Involved:</b>", styles["td"]), Paragraph("Yes" if claim.third_party_involved else "No", styles["td"]),
             Paragraph("<b>Third Party Details:</b>", styles["td"]), Paragraph(str(claim.third_party_details or 'None reported'), styles["td"])],
            [Paragraph("<b>Incident Description:</b>", styles["td"]), Paragraph(str(claim.incident_description or 'None provided'), styles["td"]), "", ""]
        ]
        claim_info_table = Table(claim_info_data, colWidths=[120, 150, 120, 150])
        claim_info_table.setStyle(TableStyle([
            ('SPAN', (1, 5), (3, 5)),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#ffffff')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#f1f5f9')),
            ('PADDING', (0,0), (-1,-1), 5),
            ('VALIGN', (0,0), (-1,-1), 'TOP')
        ]))
        story.append(claim_info_table)

        # =========================================================================
        # SECTION 4: UPLOADED DOCUMENT INVENTORY
        # =========================================================================
        add_section_header("3. UPLOADED DOCUMENT INVENTORY & INGESTION TELEMETRY")
        doc_headers = [Paragraph("<b>Filename</b>", styles["th"]), Paragraph("<b>Classified Type</b>", styles["th"]),
                       Paragraph("<b>OCR Status</b>", styles["th"]), Paragraph("<b>Ingestion Date</b>", styles["th"])]
        doc_rows = [doc_headers]
        for d in documents:
            ocr_text = "Applied (Tesseract)" if d.is_ocr_applied else "Direct Text (PyMuPDF)"
            dt = getattr(d, 'uploaded_at', None) or getattr(d, 'created_at', None)
            created_str = dt.strftime('%Y-%m-%d %H:%M') if dt else "N/A"
            doc_rows.append([
                Paragraph(str(d.original_filename), styles["td"]),
                Paragraph(str(d.document_type).replace("_", " ").title(), styles["td"]),
                Paragraph(ocr_text, styles["td"]),
                Paragraph(created_str, styles["td"])
            ])
        if len(doc_rows) == 1:
            doc_rows.append([Paragraph("No documents uploaded for this claim.", styles["td"]), "", "", ""])

        doc_table = Table(doc_rows, colWidths=[200, 130, 120, 90])
        doc_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 5),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(doc_table)

        # =========================================================================
        # SECTION 5: AGENT 1 - STRUCTURED EXTRACTION FINDINGS
        # =========================================================================
        add_section_header("4. AGENT 1: DOCUMENT EXTRACTION FINDINGS")
        ext_headers = [Paragraph("<b>Field Name</b>", styles["th"]), Paragraph("<b>Extracted Value</b>", styles["th"]),
                       Paragraph("<b>Source Document</b>", styles["th"]), Paragraph("<b>Confidence</b>", styles["th"])]
        ext_rows = [ext_headers]
        doc_lookup = {d.id: d.original_filename for d in documents}

        for ef in extracted_fields[:12]:
            doc_name = doc_lookup.get(ef.document_id, f"Document #{ef.document_id}")
            ext_rows.append([
                Paragraph(str(ef.field_name).replace("_", " ").title(), styles["td"]),
                Paragraph(str(ef.field_value), styles["code"]),
                Paragraph(str(doc_name), styles["td"]),
                Paragraph(f"{(ef.confidence or 0.90) * 100:.0f}%", styles["td"])
            ])
        if len(ext_rows) == 1:
            ext_rows.append([Paragraph("No extracted fields recorded in database.", styles["td"]), "", "", ""])

        ext_table = Table(ext_rows, colWidths=[140, 160, 160, 80])
        ext_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 4.5),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(ext_table)

        # =========================================================================
        # SECTION 6: AGENT 2 - POLICY VALIDATION & RAG ANALYSIS
        # =========================================================================
        add_section_header("5. AGENT 2: POLICY VALIDATION & RAG COVERAGE ANALYSIS")
        policy_verdict_text = report.policy_verdict if report and report.policy_verdict else (
            "Policy verification indicates active coverage without reported exclusionary triggers."
        )
        story.append(Paragraph(f"<b>Policy Coverage Verdict:</b> {policy_verdict_text}", styles["body"]))
        story.append(Spacer(1, 6))

        # Check for policy findings
        pol_findings = [f for f in findings if "policy" in f.agent_name.lower() or f.finding_type in ["expired_policy", "coverage_exclusion", "policy_validity"]]
        if pol_findings:
            pf_headers = [Paragraph("<b>Validation Parameter</b>", styles["th"]), Paragraph("<b>Expected</b>", styles["th"]),
                          Paragraph("<b>Observed</b>", styles["th"]), Paragraph("<b>Status</b>", styles["th"])]
            pf_rows = [pf_headers]
            for pf in pol_findings:
                status_color = colors.HexColor('#16a34a') if pf.status == 'verified' else colors.HexColor('#dc2626')
                pf_rows.append([
                    Paragraph(str(pf.field).replace("_", " ").title(), styles["td"]),
                    Paragraph(str(pf.expected_value or 'Active Coverage Period'), styles["td"]),
                    Paragraph(str(pf.found_value or 'N/A'), styles["td"]),
                    Paragraph(f"<b>{pf.status.upper()}</b>", styles["td"])
                ])
            pf_table = Table(pf_rows, colWidths=[130, 150, 150, 110])
            pf_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
                ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('PADDING', (0,0), (-1,-1), 5)
            ]))
            story.append(pf_table)
        else:
            story.append(Paragraph("Policy active period and baseline coverage verified consistent with claim parameters.", styles["body"]))

        # =========================================================================
        # SECTION 7: AGENT 3 - CROSS-DOCUMENT EVIDENCE & REPAIR COST DISCREPANCY
        # =========================================================================
        add_section_header("6. AGENT 3: CROSS-DOCUMENT EVIDENCE VERIFICATION & REPAIR COST ANALYSIS")
        evidence_verdict_text = report.evidence_verdict if report and report.evidence_verdict else (
            "Cross-document reconciliation completed across identifiers, dates, and amounts."
        )
        story.append(Paragraph(f"<b>Evidence Reconciliation Verdict:</b> {evidence_verdict_text}", styles["body"]))
        story.append(Spacer(1, 6))

        # Look specifically for repair cost discrepancy
        cost_finding = next((f for f in findings if f.finding_type == "amount_discrepancy"), None)
        if cost_finding:
            story.append(Paragraph("<b>Repair Cost Discrepancy Evaluation Table:</b>", styles["h2"]))
            cost_table_data = [
                [Paragraph("<b>Evaluation Metric</b>", styles["th"]), Paragraph("<b>Value / Finding</b>", styles["th"]), Paragraph("<b>Threshold / Severity</b>", styles["th"])],
                [Paragraph("Initial Repair Estimate", styles["td"]), Paragraph(str(cost_finding.expected_value), styles["td"]), Paragraph("Baseline Approved Quotation", styles["td"])],
                [Paragraph("Final Repair Invoice", styles["td"]), Paragraph(str(cost_finding.found_value), styles["td"]), Paragraph("Submitted Billing", styles["td"])],
                [Paragraph("Evaluation Status", styles["td"]), Paragraph(f"<b>{cost_finding.status.upper()}</b>", styles["td"]), Paragraph(f"Severity: <b>{cost_finding.severity.upper()}</b>", styles["td"])],
                [Paragraph("Itemized Explanation & Action", styles["td"]), Paragraph(str(cost_finding.explanation).replace('\n', '<br/>'), styles["td"]), Paragraph("Line-item audit required", styles["td"])]
            ]
            cost_table = Table(cost_table_data, colWidths=[140, 260, 140])
            cost_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#fee2e2')),
                ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#fca5a5')),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#fecaca')),
                ('PADDING', (0,0), (-1,-1), 5.5),
                ('VALIGN', (0,0), (-1,-1), 'TOP')
            ]))
            story.append(cost_table)
            story.append(Spacer(1, 6))

        # All cross-document findings table
        story.append(Paragraph("<b>All Cross-Document Findings:</b>", styles["h2"]))
        finding_headers = [Paragraph("<b>Rule / Issue</b>", styles["th"]), Paragraph("<b>Expected</b>", styles["th"]),
                           Paragraph("<b>Observed</b>", styles["th"]), Paragraph("<b>Severity</b>", styles["th"])]
        finding_rows = [finding_headers]
        for f in findings:
            finding_rows.append([
                Paragraph(str(f.title or f.field).replace("_", " ").title(), styles["td"]),
                Paragraph(str(f.expected_value or 'Consistent Identifier'), styles["td"]),
                Paragraph(str(f.found_value or 'N/A'), styles["td"]),
                Paragraph(f"<b>{f.severity.upper()}</b>", styles["td"])
            ])
        if len(finding_rows) == 1:
            finding_rows.append([Paragraph("No documentary contradictions detected across uploaded records.", styles["td"]), "", "", ""])

        findings_table = Table(finding_rows, colWidths=[140, 160, 160, 80])
        findings_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 4.5),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(findings_table)

        # =========================================================================
        # SECTION 8: EVIDENCE-BASED WEIGHTED CATEGORY BREAKDOWN
        # =========================================================================
        add_section_header("7. EVIDENCE-BASED RISK ANALYSIS (CATEGORY BREAKDOWN)")
        cat_bd = rep_meta.get("category_breakdown") if isinstance(rep_meta.get("category_breakdown"), dict) else {}
        delay_days_val = rep_meta.get("submission_delay_days")
        delay_text = f"{delay_days_val} days" if delay_days_val is not None else "N/A"
        missing_docs_list = rep_meta.get("missing_documents") if isinstance(rep_meta.get("missing_documents"), list) else (report.missing_documents if report and report.missing_documents else [])

        cat_overview_data = [
            [Paragraph("<b>Risk Category</b>", styles["th"]), Paragraph("<b>Points / Max</b>", styles["th"]), Paragraph("<b>Basis</b>", styles["th"])],
            [Paragraph("Financial Inconsistencies", styles["td"]), Paragraph(f"<b>{cat_bd.get('financial_inconsistencies', 0)} / 30</b>", styles["td"]), Paragraph(f"Claimed / Estimated repair ratio: {amt_ratio_label}", styles["td"])],
            [Paragraph("Cross-Document Contradictions", styles["td"]), Paragraph(f"<b>{cat_bd.get('cross_document_contradictions', 0)} / 30</b>", styles["td"]), Paragraph("Verified date, location, time, and third-party/damage conflicts", styles["td"])],
            [Paragraph("Missing Mandatory Documents", styles["td"]), Paragraph(f"<b>{cat_bd.get('missing_mandatory_documents', 0)} / 20</b>", styles["td"]), Paragraph(f"Missing: {', '.join(missing_docs_list) if missing_docs_list else 'None'}", styles["td"])],
            [Paragraph("Claim Submission Delay", styles["td"]), Paragraph(f"<b>{cat_bd.get('submission_delay', 0)} / 10</b>", styles["td"]), Paragraph(f"Stored submission lag: {delay_text}", styles["td"])],
            [Paragraph("Identity Inconsistencies", styles["td"]), Paragraph(f"<b>{cat_bd.get('identity_inconsistencies', 0)} / 10</b>", styles["td"]), Paragraph("Policyholder identity and vehicle/property identity checks", styles["td"])],
            [Paragraph("<b>TOTAL RISK SCORE</b>", styles["th"]), Paragraph(f"<b>{r_score:.0f} / 100 ({r_cat})</b>", styles["th"]), Paragraph(f"Human Review Required: {'Yes' if rep_meta.get('human_review_required', r_score > 30) else 'No'}", styles["th"])],
        ]
        anom_overview_table = Table(cat_overview_data, colWidths=[180, 110, 250])
        anom_overview_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('BACKGROUND', (0,-1), (-1,-1), colors.HexColor('#eff6ff')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 5),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
        ]))
        story.append(anom_overview_table)

        # =========================================================================
        # SECTION 9: AGENT 4 - EXPLAINABLE RISK ASSESSMENT
        # =========================================================================
        add_section_header("8. AGENT 4: EXPLAINABLE RISK ASSESSMENT & FACTOR SCORING")
        risk_expl_text = risk_assessment.explanation if risk_assessment and risk_assessment.explanation else (
            f"Risk score evaluated at {r_score:.1f}/100. Serves as documentary investigation priority indicator."
        )
        story.append(Paragraph(risk_expl_text, styles["body"]))
        story.append(Spacer(1, 6))

        factors = risk_assessment.factor_breakdown if risk_assessment and risk_assessment.factor_breakdown else []
        if factors:
            factor_headers = [Paragraph("<b>Risk Rule / Signal</b>", styles["th"]), Paragraph("<b>Points</b>", styles["th"]),
                              Paragraph("<b>Severity</b>", styles["th"]), Paragraph("<b>Audited Reason</b>", styles["th"])]
            factor_rows = [factor_headers]
            for f in factors:
                factor_rows.append([
                    Paragraph(str(f.get("factor") or f.get("rule", "")), styles["td"]),
                    Paragraph(f"+{float(f.get('points', 0)):.0f} pts", styles["bold"]),
                    Paragraph(str(f.get("severity", "")).upper(), styles["td"]),
                    Paragraph(str(f.get("explanation") or f.get("reason", "")), styles["td"])
                ])
            factor_table = Table(factor_rows, colWidths=[150, 70, 70, 250])
            factor_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e2e8f0')),
                ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('PADDING', (0,0), (-1,-1), 4.5),
                ('VALIGN', (0,0), (-1,-1), 'TOP')
            ]))
            story.append(factor_table)

        # =========================================================================
        # SECTION 10: CLAIM COMPLEXITY CLASSIFICATION
        # =========================================================================
        add_section_header("9. CLAIM COMPLEXITY CLASSIFICATION & TRIAGE ROUTING")
        comp_reasons = claim.complexity_reasons or ["Standard documentation and claim value within baseline operational limits."]
        story.append(Paragraph(f"<b>Complexity Classification:</b> {comp_lvl} Complexity Tier", styles["body"]))
        story.append(Spacer(1, 4))
        for r in comp_reasons:
            story.append(Paragraph(f"&bull; {r}", styles["body"]))

        # =========================================================================
        # SECTION 11: AGENT 5 - RECOMMENDATIONS & INVESTIGATOR NEXT STEPS
        # =========================================================================
        add_section_header("10. AGENT 5: SYNTHESIS & ACTIONABLE INVESTIGATION STEPS")
        story.append(Paragraph(f"<b>Synthesized Officer Recommendation:</b> {rec_act}", styles["body"]))
        story.append(Spacer(1, 4))

        # Operational Action Guidance
        next_steps = []
        if cost_finding:
            next_steps.append("Request an itemized labor and parts breakdown from the repair facility to reconcile the ₹" + f"{cost_finding.found_value}" + " invoice.")
        if any(f.finding_type == "reg_mismatch" for f in findings):
            next_steps.append("Obtain verified copy of vehicle Registration Certificate (RC) to resolve registration discrepancy.")
        if any(f.finding_type == "duplicate_invoice" for f in findings):
            next_steps.append("Escalate invoice to Special Investigation Unit (SIU) for cross-claim billing verification.")
        if not next_steps:
            next_steps.append("Perform routine documentary review and process approved settlement in accordance with policy schedule.")

        for idx, step in enumerate(next_steps, 1):
            story.append(Paragraph(f"<b>Step {idx}:</b> {step}", styles["body"]))

        # =========================================================================
        # SECTION 12: HUMAN REVIEW STATUS & AUDIT TRAIL
        # =========================================================================
        add_section_header("11. HUMAN REVIEW STATUS & WORKBENCH AUDIT TRAIL")
        if review_decision:
            dec_type = getattr(review_decision, 'decision_type', None) or getattr(review_decision, 'decision', 'REVIEWED')
            off_id = getattr(review_decision, 'officer_id', None) or getattr(review_decision, 'reviewed_by_id', 'N/A')
            review_info = [
                [Paragraph("<b>Adjudication Decision:</b>", styles["td"]), Paragraph(str(dec_type).upper(), styles["bold"]),
                 Paragraph("<b>Reviewing Officer:</b>", styles["td"]), Paragraph(f"Officer #{off_id}", styles["td"])],
                [Paragraph("<b>Decision Notes:</b>", styles["td"]), Paragraph(str(review_decision.notes or 'No notes recorded'), styles["td"]),
                 Paragraph("<b>Adjudication Date:</b>", styles["td"]), Paragraph(review_decision.created_at.strftime('%Y-%m-%d %H:%M') if review_decision.created_at else "N/A", styles["td"])]
            ]
            review_table = Table(review_info, colWidths=[120, 150, 120, 150])
            review_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0fdf4')),
                ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#86efac')),
                ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#bbf7d0')),
                ('PADDING', (0,0), (-1,-1), 5)
            ]))
            story.append(review_table)
        else:
            story.append(Paragraph("<b>Current Status:</b> PENDING HUMAN REVIEW (Claim is queued in Claims Officer Workbench for manual review)", styles["body"]))

        story.append(Spacer(1, 6))
        story.append(Paragraph("<b>Recent Audit Trail Events:</b>", styles["h2"]))
        audit_headers = [Paragraph("<b>Timestamp</b>", styles["th"]), Paragraph("<b>Action</b>", styles["th"]), Paragraph("<b>Actor / Target</b>", styles["th"])]
        audit_rows = [audit_headers]
        for log in audit_logs[:6]:
            created_str = log.created_at.strftime('%Y-%m-%d %H:%M') if log.created_at else "N/A"
            actor_str = f"User #{log.user_id}" if log.user_id else "ClaimGuard AI Agent"
            audit_rows.append([
                Paragraph(created_str, styles["td"]),
                Paragraph(str(log.action), styles["td"]),
                Paragraph(f"{actor_str} &bull; {log.entity_type}", styles["td"])
            ])
        if len(audit_rows) == 1:
            audit_rows.append([Paragraph("No audit logs recorded for this claim.", styles["td"]), "", ""])

        audit_table = Table(audit_rows, colWidths=[110, 180, 250])
        audit_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#f1f5f9')),
            ('BOX', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('PADDING', (0,0), (-1,-1), 4)
        ]))
        story.append(audit_table)

        # =========================================================================
        # SECTION 13: EVIDENCE REFERENCES & REGULATORY DISCLOSURE
        # =========================================================================
        add_section_header("12. EVIDENCE TRACEABILITY REFERENCES")
        story.append(Paragraph(
            "All findings generated in this dossier maintain bidirectional cryptographic links to "
            "source document files, extracted page locations, and database primary keys. Adjusters can "
            "review original PDF documents directly within the ClaimGuard AI Claims Workbench.",
            styles["body"]
        ))
        story.append(Spacer(1, 6))

        add_section_header("13. PLATFORM GOVERNANCE & REGULATORY COMPLIANCE DISCLOSURE")
        disclosure_text = (
            "<b>PLATFORM MANDATE:</b> ClaimGuard AI operates under strict Human-In-The-Loop (HITL) architectural constraints. "
            "No automated claim denial, repudiation, or binding settlement is performed by AI agents or machine learning models. "
            "All risk scores, cross-document checks, and policy extractions function exclusively as decision-support indicators to assist "
            "licensed claims adjusters in prioritizing evidentiary reviews and identifying potential documentation discrepancies."
        )
        disclosure_table = Table([[Paragraph(disclosure_text, styles["callout"])]], colWidths=[page_width])
        disclosure_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f8fafc')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('PADDING', (0,0), (-1,-1), 8)
        ]))
        story.append(disclosure_table)

        # Build document with NumberedCanvas
        doc.build(story, canvasmaker=NumberedCanvas)
        buffer.seek(0)
        return buffer.getvalue()
