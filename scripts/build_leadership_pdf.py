#!/usr/bin/env python3
"""
build_leadership_pdf.py — Aria's Agent Fleet Leadership Brief PDF

Generates a premium, dark-themed, executive-audience PDF using ReportLab.
All content sourced from README.md, AGENTS.md, and .project/docs/.

Usage:
    python3 scripts/build_leadership_pdf.py
Output:
    Arias-Agent-Fleet-Leadership-Brief.pdf
"""

import math
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
    Table, TableStyle, KeepTogether, HRFlowable, PageBreak,
    FrameBreak, NextPageTemplate
)
from reportlab.platypus.flowables import Flowable
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.graphics.shapes import (
    Drawing, Rect, Circle, Line, String, Ellipse,
    PolyLine, Polygon, Path as GPath, Group
)
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ─── Palette ────────────────────────────────────────────────────────────────
BG       = colors.HexColor("#070b14")
SURFACE  = colors.HexColor("#0d1425")
SURFACE2 = colors.HexColor("#131d33")
BORDER   = colors.HexColor("#1e2d4a")
TEXT     = colors.HexColor("#e2e8f0")
MUTED    = colors.HexColor("#64748b")
ACCENT   = colors.HexColor("#6366f1")
ACCENT2  = colors.HexColor("#818cf8")
GREEN    = colors.HexColor("#10b981")
YELLOW   = colors.HexColor("#f59e0b")
RED      = colors.HexColor("#ef4444")
BLUE     = colors.HexColor("#3b82f6")
WHITE    = colors.HexColor("#ffffff")

# Agent group colors
GRP_STRATEGY = colors.HexColor("#8b5cf6")
GRP_ARCH     = colors.HexColor("#2563eb")
GRP_IMPL     = colors.HexColor("#10b981")
GRP_QA       = colors.HexColor("#16a34a")
GRP_RELEASE  = colors.HexColor("#dc2626")
GRP_GROWTH   = colors.HexColor("#c2410c")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

# ─── Agent Roster (from dashboard_api.py AGENT_ROSTER) ─────────────────────
AGENT_ROSTER = [
    # (slug, name, role, model, color, group, rw)
    ("aria",                       "Aria",   "Chief Orchestrator",     "Opus",    "#6366f1", "Strategy",         "read"),
    ("portfolio-product-director", "Vera",   "Product Director",       "Opus",    "#8b5cf6", "Strategy",         "read"),
    ("human-liaison",              "Sage",   "Human Liaison",          "Sonnet",  "#a78bfa", "Strategy",         "read"),
    ("memory-keeper",              "Mnemo",  "Memory Keeper",          "Sonnet",  "#7c3aed", "Strategy",         "write"),
    ("chief-solution-architect",   "Atlas",  "Solution Architect",     "Opus",    "#2563eb", "Architecture",     "read"),
    ("identity-rbac-architect",    "Cipher", "RBAC Architect",         "Opus",    "#1d4ed8", "Architecture",     "read"),
    ("data-architect",             "Nexus",  "Data Architect",         "Opus",    "#1e40af", "Architecture",     "read"),
    ("ux-design-architect",        "Canvas", "UX Architect",           "Opus",    "#0891b2", "Architecture",     "read"),
    ("frontend-lead",              "Nova",   "Frontend Lead",          "Opus",    "#059669", "Implementation",   "write"),
    ("elite-frontend-experience",  "Lumis",  "Elite Frontend",         "Opus",    "#10b981", "Implementation",   "write"),
    ("elite-homepage-design",      "Apex",   "Homepage Design",        "Opus",    "#34d399", "Implementation",   "write"),
    ("frontend-worker",            "Pixel",  "Frontend Worker",        "Composer","#6ee7b7", "Implementation",   "write"),
    ("backend-lead",               "Forge",  "Backend Lead",           "GPT",     "#d97706", "Implementation",   "write"),
    ("platform-engineer",          "Bedrock","Platform Engineer",      "GPT",     "#b45309", "Implementation",   "write"),
    ("database-migration-engineer","Shift",  "DB Migration",           "GPT",     "#92400e", "Implementation",   "write"),
    ("integration-manager",        "Bridge", "Integration Manager",    "GPT",     "#78350f", "Implementation",   "write"),
    ("infrastructure-sre",         "Anchor", "Infrastructure SRE",     "GPT",     "#dc2626", "Implementation",   "write"),
    ("performance-engineer",       "Blaze",  "Performance Engineer",   "GPT",     "#ef4444", "Implementation",   "write"),
    ("qa-lead",                    "Scout",  "QA Lead",                "Gemini",  "#16a34a", "Quality",          "read"),
    ("browser-exploration-qa",     "Rover",  "Browser Exploration",    "Gemini",  "#15803d", "Quality",          "read"),
    ("rbac-persona-qa",            "Prism",  "RBAC Persona QA",        "Gemini",  "#166534", "Quality",          "read"),
    ("visual-accessibility-qa",    "Lens",   "Visual & A11y QA",       "Gemini",  "#14532d", "Quality",          "read"),
    ("security-reviewer",          "Shield", "Security Reviewer",      "Opus",    "#dc2626", "Release & Security","read"),
    ("release-manager",            "Helm",   "Release Manager",        "GPT",     "#9f1239", "Release & Security","read"),
    ("seo-director",               "Beacon", "SEO Director",           "Sonnet",  "#c2410c", "Growth & Docs",    "read"),
    ("technical-seo",              "Trace",  "Technical SEO",          "GPT",     "#ea580c", "Growth & Docs",    "write"),
    ("content-strategist",         "Quill",  "Content Strategist",     "Sonnet",  "#d97706", "Growth & Docs",    "read"),
    ("market-researcher",          "Pulse",  "Market Researcher",      "Gemini",  "#a16207", "Growth & Docs",    "read"),
    ("ai-visibility",              "Signal", "AI Visibility",          "Gemini",  "#854d0e", "Growth & Docs",    "read"),
    ("documentation-agent",        "Scribe", "Documentation",          "Sonnet",  "#92400e", "Growth & Docs",    "write"),
]

# ─── Custom Flowables ────────────────────────────────────────────────────────

class DarkRect(Flowable):
    """Full-width dark rectangle, used as page backgrounds."""
    def __init__(self, width, height, fill_color=BG, radius=0):
        super().__init__()
        self.width = width
        self.height = height
        self.fill_color = fill_color
        self.radius = radius

    def draw(self):
        self.canv.setFillColor(self.fill_color)
        if self.radius:
            self.canv.roundRect(0, 0, self.width, self.height, self.radius, fill=1, stroke=0)
        else:
            self.canv.rect(0, 0, self.width, self.height, fill=1, stroke=0)


class SectionDivider(Flowable):
    """A thin horizontal rule with accent color."""
    def __init__(self, width, color=BORDER, thickness=0.5):
        super().__init__()
        self.width = width
        self.height = 1
        self.line_color = color
        self.thickness = thickness

    def draw(self):
        self.canv.setStrokeColor(self.line_color)
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, 0, self.width, 0)


class AccentBar(Flowable):
    """A colored left-accent bar beside a title."""
    def __init__(self, width, height=24, color=ACCENT):
        super().__init__()
        self.width = width
        self.height = height
        self.bar_color = color

    def draw(self):
        # Accent bar on left
        self.canv.setFillColor(self.bar_color)
        self.canv.rect(0, 0, 3, self.height, fill=1, stroke=0)


class OrchestrationFlowDiagram(Flowable):
    """Horizontal orchestration loop diagram using vector primitives."""
    def __init__(self, width, height=100):
        super().__init__()
        self.width = width
        self.height = height

    def draw(self):
        c = self.canv
        w = self.width
        h = self.height

        steps = [
            ("@aria", ACCENT, "User\nRequest"),
            ("Orient", BLUE, "Fleet status\ndetect runtime"),
            ("Triage", ACCENT2, "One testable\ntask"),
            ("Impact", YELLOW, "Code graph\nradius"),
            ("Model\nPlan", GREEN, "Cheapest\ncapable model"),
            ("Orchestrate", ACCENT, "Squad · gates\nworktrees"),
            ("Launch\n& Govern", colors.HexColor("#0891b2"), "Permissions\ngaps"),
            ("Release", GREEN, "Report &\nrecommend"),
        ]

        n = len(steps)
        # Compact box sizing
        box_w = (w - 20) / n - 8
        box_h = 52
        box_y = (h - box_h) / 2
        gap = (w - n * box_w) / (n + 1)

        for i, (label, color, sub) in enumerate(steps):
            x = gap + i * (box_w + gap)

            # Box background
            c.setFillColor(SURFACE2)
            c.setStrokeColor(color)
            c.setLineWidth(1.0)
            c.roundRect(x, box_y, box_w, box_h, 4, fill=1, stroke=1)

            # Label
            c.setFillColor(color)
            c.setFont("Helvetica-Bold", 7.5)
            lines = label.split("\n")
            ty = box_y + box_h - 10
            for line in lines:
                c.drawCentredString(x + box_w / 2, ty, line)
                ty -= 9

            # Sub-label
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 5.5)
            sub_lines = sub.split("\n")
            ty2 = box_y + 14
            for sl in reversed(sub_lines):
                c.drawCentredString(x + box_w / 2, ty2, sl)
                ty2 -= 7

            # Arrow to next
            if i < n - 1:
                ax = x + box_w + 2
                ay = box_y + box_h / 2
                c.setStrokeColor(MUTED)
                c.setLineWidth(0.7)
                c.line(ax, ay, ax + gap - 4, ay)
                # Arrowhead using polygon
                c.setFillColor(MUTED)
                c.setStrokeColor(MUTED)
                tip_x = ax + gap - 4
                p = c.beginPath()
                p.moveTo(tip_x + 4, ay)
                p.lineTo(tip_x - 1, ay + 2.5)
                p.lineTo(tip_x - 1, ay - 2.5)
                p.close()
                c.drawPath(p, fill=1, stroke=0)

        # Escalate loop arrow (bottom)
        # From "Launch" box back to "Orchestrate"
        launch_idx = 6
        orch_idx = 5
        lx = gap + launch_idx * (box_w + gap) + box_w / 2
        ox = gap + orch_idx * (box_w + gap) + box_w / 2
        loop_y = box_y - 12

        c.setStrokeColor(RED)
        c.setLineWidth(0.7)
        c.line(lx, box_y, lx, loop_y)
        c.line(lx, loop_y, ox, loop_y)
        c.line(ox, loop_y, ox, box_y)
        # Arrow up
        c.setFillColor(RED)
        p2 = c.beginPath()
        p2.moveTo(ox, box_y)
        p2.lineTo(ox - 2.5, box_y - 5)
        p2.lineTo(ox + 2.5, box_y - 5)
        p2.close()
        c.drawPath(p2, fill=1, stroke=0)

        c.setFillColor(RED)
        c.setFont("Helvetica", 5.5)
        c.drawCentredString((lx + ox) / 2, loop_y - 8, "escalate / re-plan")


class HubAndSpokeDiagram(Flowable):
    """Hub-and-spoke fleet diagram with Aria at center."""
    def __init__(self, width, height=220):
        super().__init__()
        self.width = width
        self.height = height

    def draw(self):
        c = self.canv
        w = self.width
        h = self.height

        cx = w / 2
        cy = h / 2 + 10

        groups = [
            ("Strategy",          GRP_STRATEGY, "Vera · Sage · Mnemo",        -120),
            ("Architecture",      GRP_ARCH,     "Atlas · Cipher\nNexus · Canvas", -60),
            ("Implementation",    GRP_IMPL,     "Nova · Forge · Bedrock\nShift · Bridge · Anchor\nBlaze · Pixel · Lumis · Apex", 0),
            ("Quality",           GRP_QA,       "Scout · Rover\nPrism · Lens",  60),
            ("Release & Security",GRP_RELEASE,  "Shield · Helm",               120),
            ("Growth & Docs",     GRP_GROWTH,   "Beacon · Trace · Quill\nPulse · Signal · Scribe", 180),
        ]

        spoke_r = min(w, h) * 0.38
        hub_r = 32

        # Draw spokes and group boxes first
        angles = [-90 + (i * 60) for i in range(6)]

        for i, (name, color, members, _) in enumerate(groups):
            angle_deg = angles[i]
            angle_rad = math.radians(angle_deg)
            sx = cx + spoke_r * math.cos(angle_rad)
            sy = cy + spoke_r * math.sin(angle_rad)

            # Spoke line
            c.setStrokeColor(color)
            c.setLineWidth(1.0)
            c.line(cx, cy, sx, sy)

            # Group box
            box_w = 90
            box_h = 44
            bx = sx - box_w / 2
            by = sy - box_h / 2

            c.setFillColor(SURFACE2)
            c.setStrokeColor(color)
            c.setLineWidth(1.2)
            c.roundRect(bx, by, box_w, box_h, 5, fill=1, stroke=1)

            # Group name
            c.setFillColor(color)
            c.setFont("Helvetica-Bold", 7)
            c.drawCentredString(sx, by + box_h - 10, name)

            # Member names
            c.setFillColor(TEXT)
            c.setFont("Helvetica", 5.5)
            member_lines = members.split("\n")
            my = by + box_h - 20
            for ml in member_lines:
                c.drawCentredString(sx, my, ml)
                my -= 7

        # User node (top-left)
        user_x = cx - spoke_r * 0.85
        user_y = cy + spoke_r * 0.55
        c.setFillColor(SURFACE)
        c.setStrokeColor(MUTED)
        c.setLineWidth(1)
        c.roundRect(user_x - 20, user_y - 10, 42, 20, 4, fill=1, stroke=1)
        c.setFillColor(TEXT)
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(user_x + 1, user_y - 4, "You")

        # Arrow from user to Aria
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.2)
        c.line(user_x + 22, user_y, cx - hub_r - 2, cy + 5)
        c.setFillColor(ACCENT)
        c.setFont("Helvetica", 5.5)
        c.drawCentredString((user_x + 22 + cx - hub_r) / 2, user_y + 5, "@aria only")

        # Hub: Aria
        # Outer glow effect (multiple circles)
        for r_offset, alpha in [(hub_r + 14, 0.06), (hub_r + 9, 0.10), (hub_r + 5, 0.15)]:
            glow = colors.HexColor("#6366f1")
            c.setFillColor(colors.Color(0.388, 0.4, 0.945, alpha=alpha))
            c.setStrokeColor(colors.Color(0,0,0,alpha=0))
            c.circle(cx, cy, r_offset, fill=1, stroke=0)

        c.setFillColor(ACCENT)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.5)
        c.circle(cx, cy, hub_r, fill=1, stroke=1)

        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(cx, cy + 4, "Aria")
        c.setFont("Helvetica", 7)
        c.setFillColor(colors.HexColor("#c7d2fe"))
        c.drawCentredString(cx, cy - 7, "Orchestrator")


class RosterGrid(Flowable):
    """Compact card grid of all 30 agents."""
    def __init__(self, width, agents):
        super().__init__()
        self.width = width
        self.agents = agents
        # 5 columns
        self.cols = 5
        self.card_w = (width - (self.cols - 1) * 4) / self.cols
        self.card_h = 52
        self.gap = 4
        rows = math.ceil(len(agents) / self.cols)
        self.height = rows * (self.card_h + self.gap)

    def draw(self):
        c = self.canv
        cols = self.cols
        card_w = self.card_w
        card_h = self.card_h
        gap = self.gap

        for i, agent in enumerate(self.agents):
            col = i % cols
            row = i // cols
            x = col * (card_w + gap)
            # Draw from top
            total_rows = math.ceil(len(self.agents) / cols)
            y = self.height - (row + 1) * (card_h + gap)

            slug, name, role, model, hex_color, group, rw = agent
            color = colors.HexColor(hex_color)

            # Card background
            c.setFillColor(SURFACE2)
            c.setStrokeColor(color)
            c.setLineWidth(0.8)
            c.roundRect(x, y, card_w, card_h, 4, fill=1, stroke=1)

            # Top color bar
            c.setFillColor(color)
            c.roundRect(x, y + card_h - 8, card_w, 8, 4, fill=1, stroke=0)
            c.rect(x, y + card_h - 8, card_w, 4, fill=1, stroke=0)

            # Name
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawCentredString(x + card_w / 2, y + card_h - 18, name)

            # Role
            c.setFillColor(TEXT)
            c.setFont("Helvetica", 6)
            # Truncate long roles
            role_str = role if len(role) <= 18 else role[:17] + "…"
            c.drawCentredString(x + card_w / 2, y + card_h - 27, role_str)

            # Model pill
            model_colors = {
                "Opus": ACCENT, "Sonnet": BLUE, "GPT": YELLOW,
                "Gemini": GREEN, "Composer": colors.HexColor("#0891b2")
            }
            mc = model_colors.get(model, MUTED)
            pill_w = 36
            pill_x = x + (card_w - pill_w) / 2
            c.setFillColor(mc)
            c.setStrokeColor(mc)
            c.roundRect(pill_x, y + 14, pill_w, 11, 4, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 5.5)
            c.drawCentredString(x + card_w / 2, y + 17, model)

            # R/W badge
            rw_color = RED if rw == "write" else MUTED
            c.setFillColor(rw_color)
            c.setFont("Helvetica", 5)
            rw_label = "WRITE" if rw == "write" else "READ"
            c.drawCentredString(x + card_w / 2, y + 5, rw_label)


class CommandCentreDashboard(Flowable):
    """Full-page faithful vector recreation of the live dashboard."""
    def __init__(self, width, height):
        super().__init__()
        self.width = width
        self.height = height

    def draw(self):
        c = self.canv
        w = self.width
        h = self.height

        # ── Background ──────────────────────────────────────────────────────
        c.setFillColor(BG)
        c.rect(0, 0, w, h, fill=1, stroke=0)

        # ── Top bar ──────────────────────────────────────────────────────────
        bar_h = 28
        c.setFillColor(SURFACE)
        c.rect(0, h - bar_h, w, bar_h, fill=1, stroke=0)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.line(0, h - bar_h, w, h - bar_h)

        # Title
        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(12, h - bar_h + 9, "Aria's Agent Fleet")
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 8)
        c.drawString(130, h - bar_h + 9, "·  Command Centre")

        # Status pill
        pill_x = w - 100
        c.setFillColor(colors.Color(0.063, 0.725, 0.506, alpha=0.2))
        c.roundRect(pill_x, h - bar_h + 7, 80, 14, 5, fill=1, stroke=0)
        c.setFillColor(GREEN)
        c.circle(pill_x + 10, h - bar_h + 14, 3, fill=1, stroke=0)
        c.setFillColor(GREEN)
        c.setFont("Helvetica-Bold", 7)
        c.drawString(pill_x + 17, h - bar_h + 10, "FLEET ACTIVE")

        # ── Tab row ──────────────────────────────────────────────────────────
        tab_y = h - bar_h - 22
        tabs = ["Orchestration", "Memory", "Code Graph"]
        tx = 12
        for i, tab in enumerate(tabs):
            tw = 80 if i == 0 else 60
            if i == 0:
                c.setFillColor(SURFACE2)
                c.setStrokeColor(ACCENT)
                c.setLineWidth(0.5)
                c.roundRect(tx, tab_y, tw, 16, 4, fill=1, stroke=1)
                c.setFillColor(ACCENT)
            else:
                c.setFillColor(colors.Color(0,0,0,alpha=0))
                c.setStrokeColor(colors.Color(0,0,0,alpha=0))
                c.setFillColor(MUTED)
            c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 7)
            c.drawCentredString(tx + tw / 2, tab_y + 5, tab)
            tx += tw + 8

        # Active tab underline
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.5)
        c.line(12, tab_y - 1, 94, tab_y - 1)

        # ── Main canvas area ────────────────────────────────────────────────
        canvas_y = 55  # bottom strip height
        canvas_h = tab_y - canvas_y - 4
        canvas_w = w - 150  # sidebar width

        # Central hub area
        hub_cx = canvas_w * 0.45
        hub_cy = canvas_y + canvas_h * 0.5
        hub_r = 28

        # Connected agent nodes (10 agents around hub)
        satellite_agents = [
            ("Forge",  "#d97706", "active",  "Backend Lead"),
            ("Nova",   "#059669", "active",  "Frontend Lead"),
            ("Scout",  "#16a34a", "running", "QA Lead"),
            ("Shield", "#dc2626", "idle",    "Security"),
            ("Atlas",  "#2563eb", "active",  "Architect"),
            ("Mnemo",  "#7c3aed", "running", "Memory"),
            ("Helm",   "#9f1239", "idle",    "Release"),
            ("Cipher", "#1d4ed8", "active",  "RBAC"),
            ("Beacon", "#c2410c", "idle",    "SEO"),
            ("Rover",  "#15803d", "running", "Browser QA"),
        ]

        sat_r = min(canvas_w * 0.34, canvas_h * 0.38)
        node_r = 16

        for i, (name, hex_col, status, role_short) in enumerate(satellite_agents):
            angle = math.radians(-90 + i * 36)
            nx = hub_cx + sat_r * math.cos(angle)
            ny = hub_cy + sat_r * math.sin(angle)

            nc = colors.HexColor(hex_col)

            # Connection line
            c.setStrokeColor(colors.Color(
                int(hex_col[1:3], 16) / 255,
                int(hex_col[3:5], 16) / 255,
                int(hex_col[5:7], 16) / 255,
                alpha=0.35
            ))
            c.setLineWidth(0.8)
            # Line from hub edge to node
            dx = nx - hub_cx
            dy = ny - hub_cy
            dist = math.sqrt(dx*dx + dy*dy)
            lx1 = hub_cx + dx * hub_r / dist
            ly1 = hub_cy + dy * hub_r / dist
            lx2 = nx - dx * node_r / dist
            ly2 = ny - dy * node_r / dist
            c.line(lx1, ly1, lx2, ly2)

            # Data packet dot on line (animated feel)
            mid_x = (lx1 + lx2) / 2
            mid_y = (ly1 + ly2) / 2
            if status in ("active", "running"):
                c.setFillColor(nc)
                c.circle(mid_x, mid_y, 2, fill=1, stroke=0)

            # Node circle
            # Glow
            c.setFillColor(colors.Color(
                int(hex_col[1:3], 16) / 255,
                int(hex_col[3:5], 16) / 255,
                int(hex_col[5:7], 16) / 255,
                alpha=0.15
            ))
            c.circle(nx, ny, node_r + 4, fill=1, stroke=0)

            c.setFillColor(SURFACE2)
            c.setStrokeColor(nc)
            c.setLineWidth(1.2)
            c.circle(nx, ny, node_r, fill=1, stroke=1)

            c.setFillColor(nc)
            c.setFont("Helvetica-Bold", 6.5)
            c.drawCentredString(nx, ny + 2, name)
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 5)
            c.drawCentredString(nx, ny - 5, role_short)

            # Status dot
            status_colors = {"active": GREEN, "running": YELLOW, "idle": MUTED}
            sc = status_colors.get(status, MUTED)
            c.setFillColor(sc)
            c.circle(nx + node_r - 4, ny + node_r - 4, 3, fill=1, stroke=0)

        # ── Aria Hub ────────────────────────────────────────────────────────
        for r_off, alpha in [(hub_r + 16, 0.05), (hub_r + 11, 0.1), (hub_r + 6, 0.18)]:
            c.setFillColor(colors.Color(0.388, 0.4, 0.945, alpha=alpha))
            c.circle(hub_cx, hub_cy, r_off, fill=1, stroke=0)

        c.setFillColor(ACCENT)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.5)
        c.circle(hub_cx, hub_cy, hub_r, fill=1, stroke=1)

        c.setFillColor(WHITE)
        c.setFont("Helvetica-Bold", 11)
        c.drawCentredString(hub_cx, hub_cy + 4, "Aria")
        c.setFont("Helvetica", 6.5)
        c.setFillColor(colors.HexColor("#c7d2fe"))
        c.drawCentredString(hub_cx, hub_cy - 7, "Orchestrator")

        # ── Right sidebar ───────────────────────────────────────────────────
        sb_x = canvas_w + 6
        sb_w = w - sb_x - 6

        c.setFillColor(SURFACE)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.roundRect(sb_x, canvas_y, sb_w, canvas_h, 4, fill=1, stroke=1)

        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawString(sb_x + 6, canvas_y + canvas_h - 14, "ACTIVE AGENTS")

        sidebar_agents = [
            ("Forge",  "Backend Lead",   "GPT",    "#d97706", "active",  "TASK-1001"),
            ("Nova",   "Frontend Lead",  "Opus",   "#059669", "active",  "TASK-1001"),
            ("Scout",  "QA Lead",        "Gemini", "#16a34a", "running", "TASK-1001"),
            ("Atlas",  "Architect",      "Opus",   "#2563eb", "active",  "TASK-1001"),
        ]

        card_h_sb = (canvas_h - 24) / 4 - 4

        for i, (name, role, model, hex_col, status, task) in enumerate(sidebar_agents):
            nc = colors.HexColor(hex_col)
            cy_card = canvas_y + canvas_h - 24 - (i + 1) * (card_h_sb + 4)

            c.setFillColor(SURFACE2)
            c.setStrokeColor(nc)
            c.setLineWidth(0.6)
            c.roundRect(sb_x + 4, cy_card, sb_w - 8, card_h_sb, 3, fill=1, stroke=1)

            # Left color strip
            c.setFillColor(nc)
            c.roundRect(sb_x + 4, cy_card, 3, card_h_sb, 2, fill=1, stroke=0)

            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 7)
            c.drawString(sb_x + 12, cy_card + card_h_sb - 10, name)

            c.setFillColor(MUTED)
            c.setFont("Helvetica", 5.5)
            c.drawString(sb_x + 12, cy_card + card_h_sb - 18, role)
            c.drawString(sb_x + 12, cy_card + 4, f"Model: {model}  ·  {task}")

            # Status
            status_colors = {"active": GREEN, "running": YELLOW, "idle": MUTED}
            sc = status_colors.get(status, MUTED)
            c.setFillColor(sc)
            c.setFont("Helvetica-Bold", 5.5)
            c.drawRightString(sb_x + sb_w - 6, cy_card + card_h_sb - 10, status.upper())
            c.circle(sb_x + sb_w - 14, cy_card + card_h_sb - 7, 2.5, fill=1, stroke=0)

        # Legend
        legend_items = [("active", GREEN), ("running", YELLOW), ("idle", MUTED)]
        lx = sb_x + 6
        ly = canvas_y + 6
        for label, lc in legend_items:
            c.setFillColor(lc)
            c.circle(lx + 4, ly + 4, 3, fill=1, stroke=0)
            c.setFont("Helvetica", 5.5)
            c.setFillColor(MUTED)
            c.drawString(lx + 10, ly + 1, label)
            lx += 36

        # ── Bottom task strip ───────────────────────────────────────────────
        strip_h = 48
        c.setFillColor(SURFACE)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.5)
        c.roundRect(0, 2, w, strip_h, 0, fill=1, stroke=1)
        c.line(0, strip_h, w, strip_h)

        c.setFillColor(MUTED)
        c.setFont("Helvetica-Bold", 6.5)
        c.drawString(8, strip_h - 12, "TASK PIPELINE")

        tasks = [
            ("TASK-1001", "Permission-Aware Saved Filters", "high",   "active",   ["Nova", "Forge", "Scout"]),
            ("TASK-1002", "Auth Schema Migration",          "critical","planning", ["Shift", "Cipher", "Shield"]),
            ("TASK-1003", "Homepage Redesign",              "medium",  "running",  ["Apex", "Beacon", "Lens"]),
            ("TASK-1004", "SEO Audit — Pricing Page",      "low",     "complete", ["Trace", "Scout"]),
        ]

        tx = 8
        ty = 8
        for task_id, title, risk, tstatus, agents_inv in tasks:
            risk_colors = {"critical": RED, "high": YELLOW, "medium": ACCENT, "low": GREEN}
            rc = risk_colors.get(risk, MUTED)
            status_colors2 = {"active": GREEN, "running": YELLOW, "planning": ACCENT, "complete": MUTED}
            sc = status_colors2.get(tstatus, MUTED)

            card_w_t = 130
            c.setFillColor(SURFACE2)
            c.setStrokeColor(sc)
            c.setLineWidth(0.6)
            c.roundRect(tx, ty, card_w_t, 32, 3, fill=1, stroke=1)

            # Risk chip
            chip_w = 36
            c.setFillColor(colors.Color(
                rc.red, rc.green, rc.blue, alpha=0.25
            ))
            c.roundRect(tx + 2, ty + 20, chip_w, 9, 2, fill=1, stroke=0)
            c.setFillColor(rc)
            c.setFont("Helvetica-Bold", 5)
            c.drawCentredString(tx + 2 + chip_w / 2, ty + 22, risk.upper())

            c.setFillColor(WHITE)
            c.setFont("Helvetica-Bold", 6)
            c.drawString(tx + 4, ty + 12, task_id)
            c.setFillColor(TEXT)
            c.setFont("Helvetica", 5.5)
            short_title = title[:22] + "…" if len(title) > 22 else title
            c.drawString(tx + 4, ty + 4, short_title)

            # Status
            c.setFillColor(sc)
            c.setFont("Helvetica-Bold", 5)
            c.drawRightString(tx + card_w_t - 4, ty + 23, tstatus.upper())

            tx += card_w_t + 5


# ─── Page Template Setup ────────────────────────────────────────────────────

def make_header_footer(canvas, doc, section_title=""):
    """Draw the persistent header bar and footer on every page."""
    page_num = doc.page
    is_cover = page_num == 1

    # Full dark background
    canvas.setFillColor(BG)
    canvas.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    if is_cover:
        return  # Cover page handles its own layout

    # Header bar
    hdr_h = 14 * mm
    canvas.setFillColor(SURFACE)
    canvas.rect(0, PAGE_H - hdr_h, PAGE_W, hdr_h, fill=1, stroke=0)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(0, PAGE_H - hdr_h, PAGE_W, PAGE_H - hdr_h)

    # Accent dot
    canvas.setFillColor(ACCENT)
    canvas.circle(MARGIN, PAGE_H - hdr_h / 2, 3, fill=1, stroke=0)

    # Fleet name
    canvas.setFillColor(TEXT)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(MARGIN + 8, PAGE_H - hdr_h / 2 - 3, "Aria's Agent Fleet")

    # Section title on right
    if section_title:
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7.5)
        canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - hdr_h / 2 - 3, section_title)

    # Footer
    ftr_y = 10 * mm
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.3)
    canvas.line(MARGIN, ftr_y, PAGE_W - MARGIN, ftr_y)

    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(MARGIN, ftr_y - 5, "Confidential — Leadership Brief")
    canvas.drawRightString(PAGE_W - MARGIN, ftr_y - 5, f"Page {page_num}")


# ─── Style Definitions ───────────────────────────────────────────────────────

def make_styles():
    return {
        "h1": ParagraphStyle("h1",
            fontName="Helvetica-Bold", fontSize=22, textColor=WHITE,
            spaceAfter=6, spaceBefore=8, leading=26),
        "h2": ParagraphStyle("h2",
            fontName="Helvetica-Bold", fontSize=14, textColor=ACCENT2,
            spaceAfter=4, spaceBefore=12, leading=18),
        "h3": ParagraphStyle("h3",
            fontName="Helvetica-Bold", fontSize=10, textColor=TEXT,
            spaceAfter=3, spaceBefore=8, leading=14),
        "body": ParagraphStyle("body",
            fontName="Helvetica", fontSize=8.5, textColor=TEXT,
            spaceAfter=4, spaceBefore=2, leading=13, alignment=TA_JUSTIFY),
        "bullet": ParagraphStyle("bullet",
            fontName="Helvetica", fontSize=8.5, textColor=TEXT,
            spaceAfter=3, spaceBefore=1, leading=13,
            leftIndent=12, bulletIndent=0),
        "muted": ParagraphStyle("muted",
            fontName="Helvetica", fontSize=7.5, textColor=MUTED,
            spaceAfter=3, spaceBefore=2, leading=11),
        "caption": ParagraphStyle("caption",
            fontName="Helvetica", fontSize=7, textColor=MUTED,
            alignment=TA_CENTER, spaceAfter=4, spaceBefore=4),
        "callout": ParagraphStyle("callout",
            fontName="Helvetica-Bold", fontSize=9, textColor=ACCENT2,
            spaceAfter=4, spaceBefore=4, leading=14),
        "mono": ParagraphStyle("mono",
            fontName="Courier", fontSize=8, textColor=GREEN,
            spaceAfter=2, spaceBefore=2, leading=12,
            backColor=SURFACE2, leftIndent=6, rightIndent=6),
        "cta": ParagraphStyle("cta",
            fontName="Helvetica-Bold", fontSize=18, textColor=ACCENT,
            alignment=TA_CENTER, spaceAfter=6, spaceBefore=6, leading=24),
    }


# ─── Section helpers ─────────────────────────────────────────────────────────

def section_header(num, title, styles):
    """Return flowables for a numbered section header."""
    return [
        Spacer(1, 3 * mm),
        Paragraph(f"<font color='#6366f1'>{num:02d}</font>  {title}", styles["h1"]),
        SectionDivider(CONTENT_W, ACCENT, 1.5),
        Spacer(1, 3 * mm),
    ]


def sub_header(title, styles):
    return [
        Spacer(1, 2 * mm),
        Paragraph(title, styles["h2"]),
    ]


def bullet_item(text, styles, color=ACCENT2):
    return Paragraph(f"<bullet bulletColor='{color.hexval()}'><font color='{color.hexval()}'>▸</font></bullet>  {text}", styles["bullet"])


def make_dark_table(data, col_widths, header_bg=SURFACE2, row_bg=SURFACE,
                    alt_bg=None, accent_col=0):
    """Build a dark-themed table."""
    n_rows = len(data)
    n_cols = len(data[0]) if data else 1

    style_cmds = [
        ("BACKGROUND",    (0, 0), (-1, 0),  header_bg),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  ACCENT2),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0),  7.5),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 1), (-1, -1), 7.5),
        ("TEXTCOLOR",     (0, 1), (-1, -1), TEXT),
        ("BACKGROUND",    (0, 1), (-1, -1), row_bg),
        ("LINEBELOW",     (0, 0), (-1, 0),  0.5, BORDER),
        ("LINEBELOW",     (0, 1), (-1, -2), 0.3, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [row_bg, SURFACE2 if alt_bg is None else alt_bg]),
        ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ("TOPPADDING",    (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TEXTCOLOR",     (accent_col, 1), (accent_col, -1), ACCENT2),
        ("FONTNAME",      (accent_col, 1), (accent_col, -1), "Helvetica-Bold"),
    ]

    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle(style_cmds))
    return t


# ─── Cover Page ─────────────────────────────────────────────────────────────

def draw_cover(canvas, doc):
    """Draw a full-bleed dark cover page."""
    canvas.saveState()
    w, h = PAGE_W, PAGE_H

    # Full background
    canvas.setFillColor(BG)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)

    # Large decorative circle (glow behind title)
    for r, alpha in [(160, 0.03), (120, 0.05), (80, 0.08)]:
        canvas.setFillColor(colors.Color(0.388, 0.4, 0.945, alpha=alpha))
        canvas.circle(w * 0.72, h * 0.58, r, fill=1, stroke=0)

    # Decorative grid lines (very subtle)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.3)
    for i in range(0, int(w), 30):
        canvas.line(i, 0, i, h)
    for j in range(0, int(h), 30):
        canvas.line(0, j, w, j)

    # Overlay gradient panels
    canvas.setFillColor(colors.Color(0.027, 0.043, 0.078, alpha=0.85))
    canvas.rect(0, 0, w * 0.65, h, fill=1, stroke=0)

    # Left accent bar
    canvas.setFillColor(ACCENT)
    canvas.rect(MARGIN, h * 0.15, 4, h * 0.70, fill=1, stroke=0)

    # Category label
    canvas.setFillColor(ACCENT)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawString(MARGIN + 14, h * 0.86, "EXECUTIVE PRODUCT BRIEF  ·  CONFIDENTIAL")

    # Main title
    canvas.setFillColor(WHITE)
    canvas.setFont("Helvetica-Bold", 36)
    canvas.drawString(MARGIN + 14, h * 0.73, "Aria's")
    canvas.setFillColor(ACCENT)
    canvas.setFont("Helvetica-Bold", 36)
    canvas.drawString(MARGIN + 14, h * 0.64, "Agent Fleet")

    # Subtitle
    canvas.setFillColor(TEXT)
    canvas.setFont("Helvetica", 12)
    canvas.drawString(MARGIN + 14, h * 0.57,
        "An autonomous, model-aware engineering organisation")
    canvas.drawString(MARGIN + 14, h * 0.53, "led by Aria — your single point of contact.")

    # Tagline
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 9)
    canvas.drawString(MARGIN + 14, h * 0.47,
        "Type  @aria <goal>  and the fleet does the rest.")

    # Thin separator
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN + 14, h * 0.43, w * 0.62, h * 0.43)

    # Key stats row
    stats = [
        ("30", "Specialist Agents"),
        ("20", "Governance Rules"),
        ("12", "Reusable Skills"),
        ("4", "Runtimes Supported"),
    ]
    stat_x = MARGIN + 14
    stat_y = h * 0.36
    for val, label in stats:
        canvas.setFillColor(ACCENT)
        canvas.setFont("Helvetica-Bold", 22)
        canvas.drawString(stat_x, stat_y, val)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(stat_x, stat_y - 10, label)
        stat_x += 70

    # Runtimes list
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN + 14, h * 0.27, "Runs on:")
    rts = ["Cursor", "Claude Code", "Codex", "Kimi"]
    rx = MARGIN + 55
    for rt in rts:
        canvas.setFillColor(SURFACE2)
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        rw = canvas.stringWidth(rt, "Helvetica-Bold", 7.5) + 12
        canvas.roundRect(rx, h * 0.263, rw, 13, 4, fill=1, stroke=1)
        canvas.setFillColor(TEXT)
        canvas.setFont("Helvetica-Bold", 7.5)
        canvas.drawString(rx + 6, h * 0.268, rt)
        rx += rw + 6

    # Bottom bar
    canvas.setFillColor(SURFACE)
    canvas.rect(0, 0, w, h * 0.12, fill=1, stroke=0)
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(0, h * 0.12, w, h * 0.12)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7)
    canvas.drawString(MARGIN, h * 0.065, "Confidential — Leadership Brief")
    canvas.drawRightString(w - MARGIN, h * 0.065, "Aria's Agent Fleet  ·  2026")

    canvas.restoreState()


# ─── Page Template Callbacks ─────────────────────────────────────────────────

def make_page_callback(section):
    def _cb(canvas, doc):
        make_header_footer(canvas, doc, section)
    return _cb


# ─── Build Document ──────────────────────────────────────────────────────────

def build_pdf(output_path: str):
    styles = make_styles()

    # Frame for cover (no margins needed — cover is drawn in onFirstPage)
    cover_frame = Frame(0, 0, PAGE_W, PAGE_H, leftPadding=0, rightPadding=0,
                        topPadding=0, bottomPadding=0)

    # Standard content frame
    HDR_H = 14 * mm
    FTR_H = 14 * mm
    content_frame = Frame(MARGIN, FTR_H, CONTENT_W, PAGE_H - HDR_H - FTR_H,
                          leftPadding=0, rightPadding=0, topPadding=4,
                          bottomPadding=4)

    section_callbacks = {
        "cover":      make_page_callback(""),
        "exec":       make_page_callback("01 — Executive Summary"),
        "aria":       make_page_callback("02 — How Aria Thinks & Works"),
        "fleet":      make_page_callback("03 — The Fleet: Hub-and-Spoke"),
        "roster":     make_page_callback("04 — Meet the Team"),
        "agents":     make_page_callback("05 — How the Agents Work"),
        "models":     make_page_callback("06 — Model Economy"),
        "governance": make_page_callback("07 — Governance & Trust"),
        "cando":      make_page_callback("08 — What It Can Do For You"),
        "dashboard":  make_page_callback("09 — Command-Centre Dashboard"),
        "closing":    make_page_callback("10 — Get Started"),
    }

    templates = [
        PageTemplate("cover", frames=[cover_frame],
                     onPage=draw_cover),
    ]
    for key, cb in section_callbacks.items():
        if key == "cover":
            continue
        templates.append(PageTemplate(key, frames=[content_frame], onPage=cb))

    doc = BaseDocTemplate(output_path, pagesize=A4,
                          leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=14*mm, bottomMargin=14*mm)
    doc.addPageTemplates(templates)

    story = []

    # ── COVER PAGE ─────────────────────────────────────────────────────────
    story.append(NextPageTemplate("exec"))
    story.append(PageBreak())

    # ── 01 EXECUTIVE SUMMARY ──────────────────────────────────────────────
    story += section_header(1, "Executive Summary", styles)
    story.append(Paragraph(
        "Aria's Agent Fleet is a self-contained, project-agnostic engineering organisation "
        "of 30 named AI agents. Drop it into any codebase and you get an orchestrator, "
        "a full specialist team, a governance framework, a live dashboard, and a persistent "
        "knowledge graph — running on Cursor, Claude Code, Codex, or Kimi.",
        styles["body"]
    ))
    story.append(Spacer(1, 4 * mm))

    bullets = [
        ("<b>One entry point.</b> The user only ever speaks to <font color='#818cf8'>@aria</font>. "
         "Aria triages, plans, orchestrates, and governs — the rest of the fleet is invisible to the user."),
        ("<b>Cheapest capable model per role.</b> Each role has a capability tier; Aria resolves "
         "the lowest-cost model whose tiers cover it — Opus for deep orchestration and architecture, "
         "smaller models for docs, QA exploration, and content."),
        ("<b>Ships features end-to-end.</b> Product spec → architecture & RBAC → backend + frontend "
         "+ migration (in isolated git worktrees) → functional, permission, and visual QA → independent "
         "security review → documentation → release checklist. No agent reviews or approves its own work."),
        ("<b>Governed & auditable.</b> 20 rules inject discipline into every session. Permissions are "
         "brokered by Aria (default deny, logged ledger). Capability gaps are created, not faked."),
        ("<b>Runs on any runtime.</b> Cursor, Claude Code, Codex, Kimi — one fleet, same rules, "
         "same agents. Aria detects the runtime and adapts automatically."),
        ("<b>Saves cost via model economy + lite triage.</b> Flagships only where mistakes are "
         "hard to undo; small models handle the rest. Light requests automatically downshift Aria "
         "herself to a cheaper tier — without compromising safety on risky work."),
    ]
    for b in bullets:
        story.append(bullet_item(b, styles))
        story.append(Spacer(1, 1.5 * mm))

    story.append(Spacer(1, 4 * mm))
    story.append(SectionDivider(CONTENT_W, BORDER))
    story.append(Spacer(1, 3 * mm))

    # Key numbers callout
    kn_data = [
        ["30 Agents", "20 Rules", "12 Skills", "35+ Scripts", "4 Runtimes"],
        ["Across 6 functional\ngroups", "Injected into every\nagent session",
         "Reusable task\ntemplates", "Every workflow is\nscripted & reusable",
         "Cursor · Claude Code\nCodex · Kimi"],
    ]
    kn_widths = [CONTENT_W / 5] * 5
    kn_table = Table(kn_data, colWidths=kn_widths)
    kn_table.setStyle(TableStyle([
        ("BACKGROUND",  (0, 0), (-1, 0),  SURFACE2),
        ("BACKGROUND",  (0, 1), (-1, 1),  SURFACE),
        ("TEXTCOLOR",   (0, 0), (-1, 0),  ACCENT),
        ("TEXTCOLOR",   (0, 1), (-1, 1),  MUTED),
        ("FONTNAME",    (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTSIZE",    (0, 0), (-1, 0),  14),
        ("FONTNAME",    (0, 1), (-1, 1),  "Helvetica"),
        ("FONTSIZE",    (0, 1), (-1, 1),  7),
        ("ALIGN",       (0, 0), (-1, -1), "CENTER"),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("LINEBELOW",   (0, 0), (-1, 0),  0.5, BORDER),
        ("BOX",         (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID",   (0, 0), (-1, -1), 0.3, BORDER),
        ("ROUNDCORNERS",(0, 0), (-1, -1), 4),
    ]))
    story.append(kn_table)

    story.append(NextPageTemplate("aria"))
    story.append(PageBreak())

    # ── 02 HOW ARIA THINKS & WORKS ────────────────────────────────────────
    story += section_header(2, "How Aria Thinks & Works", styles)

    story.append(Paragraph(
        "Aria is the Chief Orchestrator and the sole point of contact. She does not write "
        "production code — her job is to turn a human request into a correct, minimal, "
        "well-evidenced result by deciding <i>who</i> does <i>what</i>, <i>with which model</i>, "
        "<i>on which runtime</i>, and <i>under which permissions</i>.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))

    story += sub_header("Aria's 5 Guiding Questions", styles)
    questions = [
        ("What is actually being asked?",
         "Reduce the request to a single testable outcome. If it is vague, Aria narrows it before assigning anyone."),
        ("What does it touch?",
         "Which product areas, shared capabilities, and files — via the live code graph — form the impact radius. Agents never guess what will break."),
        ("Who is the minimum squad?",
         "The fewest agents that can do it safely. More agents = more cost and more conflicting edits."),
        ("What does it cost?",
         "For the active runtime, Aria resolves the cheapest capable model per role and prefers the smallest squad."),
        ("What could go wrong?",
         "Risk level, required gates (security, QA, migration, release), and which decisions need a human."),
    ]
    q_data = [["#", "Question", "Purpose"]] + [
        [str(i + 1), f"<b>{q}</b>", a] for i, (q, a) in enumerate(questions)
    ]
    q_rows = [[q_data[0][0], q_data[0][1], q_data[0][2]]] + [
        [str(i + 1), Paragraph(f"<b>{q}</b>", styles["muted"]), Paragraph(a, styles["muted"])]
        for i, (q, a) in enumerate(questions)
    ]
    q_table = make_dark_table(q_rows, [12 * mm, 60 * mm, CONTENT_W - 72 * mm])
    story.append(q_table)
    story.append(Spacer(1, 4 * mm))

    story += sub_header("The Orchestration Loop", styles)
    story.append(Paragraph(
        "Aria runs this loop for every request. You interact only at the two ends — "
        "the initial <font color='#818cf8'>@aria</font> command and any human approval decisions "
        "Sage surfaces.",
        styles["body"]
    ))
    story.append(Spacer(1, 2 * mm))
    story.append(OrchestrationFlowDiagram(CONTENT_W, 100))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "The red return arrow represents escalation — when a gate fails or a decision is needed, "
        "Aria re-plans rather than improvising. The loop is re-entered after each agent finishes, "
        "advancing the next ready agents until the full gate table is green.",
        styles["muted"]
    ))
    story.append(Spacer(1, 4 * mm))

    story += sub_header("Aria's Control Plane", styles)
    story.append(Paragraph(
        "Aria can reach into any running agent session mid-flight using <font color='#10b981'>aria_control.py</font>: "
        "send a steering message, pause an agent at its next checkpoint, stop an agent and preserve its "
        "work, or emergency-stop the entire fleet for a production incident. She watches heartbeat files — "
        "30 minutes stale triggers a check-in; 60 minutes triggers a stall assumption.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))

    # Control plane mini-table
    cp_rows = [
        ["Signal", "Effect"],
        ["message", "Agent reads the message and continues — used for real-time steering"],
        ["pause",   "Agent stops at its next checkpoint — awaits a human decision"],
        ["stop",    "Agent preserves its work and halts — used for conflicts or incidents"],
        ["--all stop", "Emergency halt of every active agent on a task"],
    ]
    cp_styled = [[Paragraph(r[0], styles["mono"] if i > 0 else ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2)),
                  Paragraph(r[1], styles["muted"])] for i, r in enumerate(cp_rows)]
    cp_table = make_dark_table(cp_styled, [35 * mm, CONTENT_W - 35 * mm])
    story.append(cp_table)

    story.append(NextPageTemplate("fleet"))
    story.append(PageBreak())

    # ── 03 THE FLEET: HUB-AND-SPOKE ───────────────────────────────────────
    story += section_header(3, "The Fleet: Hub-and-Spoke", styles)
    story.append(Paragraph(
        "The user talks only to Aria. Aria summons the specialists. Each group owns a distinct "
        "engineering domain; every agent runs in its own session; write-capable agents operate in "
        "their own git worktree — so the fleet moves fast without agents colliding.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))
    story.append(HubAndSpokeDiagram(CONTENT_W, 230))
    story.append(Spacer(1, 3 * mm))

    # Group summary table
    grp_rows = [
        ["Group", "Agents", "Domain"],
        ["Strategy",           "Aria · Vera · Sage · Mnemo",                    "Orchestration, product direction, human decisions, persistent memory"],
        ["Architecture",       "Atlas · Cipher · Nexus · Canvas",               "Solution design, RBAC, data modelling, UX architecture — all read-only"],
        ["Implementation",     "Nova · Lumis · Apex · Pixel · Forge · Bedrock\nShift · Bridge · Anchor · Blaze",
                                                                                 "Frontend, backend, platform, DB, integration, infra — all write-capable in isolated worktrees"],
        ["Quality",            "Scout · Rover · Prism · Lens",                  "Functional QA, browser exploration, RBAC persona testing, visual & accessibility"],
        ["Release & Security", "Shield · Helm",                                 "Independent threat review and release gate management"],
        ["Growth & Docs",      "Beacon · Trace · Quill · Pulse · Signal · Scribe", "SEO, content, market research, AI-visibility, documentation"],
    ]
    grp_styled = [[Paragraph(str(c), ParagraphStyle("gh", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2))
                   for c in grp_rows[0]]]
    grp_colors = [None, GRP_STRATEGY, GRP_ARCH, GRP_IMPL, GRP_QA, GRP_RELEASE, GRP_GROWTH]
    for i, row in enumerate(grp_rows[1:], 1):
        gc = grp_colors[i]
        grp_styled.append([
            Paragraph(f"<font color='{gc.hexval()}'><b>{row[0]}</b></font>", styles["muted"]),
            Paragraph(row[1], styles["muted"]),
            Paragraph(row[2], styles["muted"]),
        ])
    grp_table = make_dark_table(grp_styled,
                                [32 * mm, 52 * mm, CONTENT_W - 84 * mm],
                                accent_col=0)
    story.append(grp_table)

    story.append(NextPageTemplate("roster"))
    story.append(PageBreak())

    # ── 04 MEET THE TEAM (ROSTER) ─────────────────────────────────────────
    story += section_header(4, "Meet the Team", styles)
    story.append(Paragraph(
        "30 named specialists across 6 functional groups. Each agent has a unique persona, "
        "a defined model tier, and a clear read/write designation. Aria (the orchestrator) "
        "summons whichever subset is needed for each task.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))
    story.append(RosterGrid(CONTENT_W, AGENT_ROSTER))
    story.append(Spacer(1, 4 * mm))

    # Legend
    legend_data = [
        ["Model", "Tier", "Typical work"],
        ["Opus",    "deep",     "Orchestration, architecture, security, elite design"],
        ["Sonnet",  "code / balanced", "Frontend lead, docs, content, liaison"],
        ["GPT",     "code",     "Backend, platform, DB, integration, infra, release, technical SEO"],
        ["Gemini",  "qa / research / fast", "QA testing, browser exploration, market & AI-visibility research"],
        ["Composer","balanced", "Frontend worker — well-scoped UI tasks"],
    ]
    legend_styled = [[Paragraph(c, ParagraphStyle("lh", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2))
                      for c in legend_data[0]]]
    model_colors_map = {"Opus": ACCENT, "Sonnet": BLUE, "GPT": YELLOW, "Gemini": GREEN, "Composer": colors.HexColor("#0891b2")}
    for row in legend_data[1:]:
        mc = model_colors_map.get(row[0], MUTED)
        legend_styled.append([
            Paragraph(f"<font color='{mc.hexval()}'><b>{row[0]}</b></font>", styles["muted"]),
            Paragraph(row[1], styles["muted"]),
            Paragraph(row[2], styles["muted"]),
        ])
    legend_table = make_dark_table(legend_styled, [25 * mm, 40 * mm, CONTENT_W - 65 * mm])
    story.append(legend_table)

    story.append(NextPageTemplate("agents"))
    story.append(PageBreak())

    # ── 05 HOW THE AGENTS WORK ────────────────────────────────────────────
    story += section_header(5, "How the Agents Work", styles)

    story += sub_header("Agent Anatomy", styles)
    story.append(Paragraph(
        "Each agent is defined by a Markdown file in <font color='#10b981'>.cursor/agents/&lt;slug&gt;.md</font> "
        "with YAML frontmatter (name, description, model: inherit, readonly flag) and a body that states "
        "the agent's mission, responsibilities, required deliverables, constraints, and completion contract. "
        "<font color='#818cf8'>model: inherit</font> is deliberate — the actual model is chosen per runtime "
        "by Aria for the cheapest capable fit.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))

    story += sub_header("Read-Only vs Write-Capable", styles)
    rw_data = [
        ["Type", "Who", "What they produce", "Code access"],
        ["Read-only",
         "Aria · architects · QA · security\nproduct · SEO/research",
         "Plans, ADRs, contracts, reviews, evidence — never production code",
         "No write access"],
        ["Write-capable",
         "Frontend · backend · platform\nDB · infra · docs · elite design",
         "Implementation — each in its own isolated git worktree",
         "Scoped write — own worktree only"],
    ]
    rw_styled = [[Paragraph(c, ParagraphStyle("rwh", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2))
                  for c in rw_data[0]]]
    for row in rw_data[1:]:
        rw_styled.append([Paragraph(c, styles["muted"]) for c in row])
    rw_table = make_dark_table(rw_styled, [22*mm, 45*mm, 55*mm, CONTENT_W - 122*mm])
    story.append(rw_table)
    story.append(Spacer(1, 4 * mm))

    story += sub_header("The Lifecycle Every Agent Follows", styles)

    lifecycle_steps = [
        ("1", "Warm-start",        GREEN,
         "scripts/warm_start_agent.sh generates the agent's context brief, impact radius, "
         "scope-lock directory, control-signal file, and the exact opening prompt. "
         "Agents never cold-start — they begin with pre-loaded context from Mnemo's knowledge graph."),
        ("2", "Scope lock",        ACCENT,
         "The agent declares the exact files it will touch (.project/tasks/<TASK>/scope-locks/<agent>.lock) "
         "and stays inside that boundary. Scope changes must go through Aria."),
        ("3", "Work with resilience", YELLOW,
         "Write a checkpoint every ~50–80 lines of output, a heartbeat so Aria knows the agent is alive, "
         "and re-check the control signal at each checkpoint — Aria may message, redirect, pause, or stop it mid-flight."),
        ("4", "Completion report", BLUE,
         "Status (completed/blocked/failed), files changed, tests run, acceptance results, "
         "security/data impact, rollback method, evidence paths, and recommended next owner."),
        ("5", "Ready signal",      GREEN,
         ".project/tasks/<TASK>/signals/<agent>.ready tells the pipeline this stage is done. "
         "run_next_agents.sh then starts whatever is unblocked in the dependency graph."),
    ]

    for step_num, step_name, step_color, step_desc in lifecycle_steps:
        lc_data = [[
            Paragraph(step_num, ParagraphStyle("sn", fontName="Helvetica-Bold", fontSize=12,
                                               textColor=step_color, alignment=TA_CENTER)),
            Paragraph(f"<b><font color='{step_color.hexval()}'>{step_name}</font></b><br/>"
                      f"<font color='#94a3b8'>{step_desc}</font>",
                      ParagraphStyle("sd", fontName="Helvetica", fontSize=8,
                                     leading=12, textColor=TEXT)),
        ]]
        lc_t = Table(lc_data, colWidths=[10 * mm, CONTENT_W - 10 * mm])
        lc_t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (0, 0), 4),
            ("LEFTPADDING", (1, 0), (1, 0), 8),
        ]))
        story.append(lc_t)

    story.append(Spacer(1, 4 * mm))
    story += sub_header("File-Based Collaboration", styles)
    story.append(Paragraph(
        "There is no shared chat. Collaboration is file-based and split in two tiers: "
        "<b>what to build</b> (scope, assignment, contracts, conflicts) always routes through Aria; "
        "<b>how to build it</b> (a technical detail of already-assigned work) can be a direct peer "
        "consultation file — recorded so the decision is auditable. "
        "Anti-patterns are banned: invisible decisions, scope creep via peers, approval by consultation, "
        "and round-robin delegation.",
        styles["body"]
    ))

    story.append(NextPageTemplate("models"))
    story.append(PageBreak())

    # ── 06 MODEL ECONOMY ──────────────────────────────────────────────────
    story += section_header(6, "Model Economy — What Goes to Which Model & Why", styles)
    story.append(Paragraph(
        "The fleet never hard-codes a vendor model. Each role declares a capability tier; "
        "for the active runtime, the orchestrator picks the cheapest model whose tiers cover that role. "
        "<b>Rule of thumb: the cost of a mistake decides the model, not the size of the task.</b>",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))

    tier_rows = [
        ["Tier", "Work type", "Example agents", "Anthropic", "OpenAI", "Why this tier"],
        ["deep",
         "Orchestration, architecture, RBAC/identity, data modelling, security, elite design",
         "Aria · Atlas · Cipher · Nexus · Canvas · Shield · Lumis · Apex",
         "Opus", "GPT-5.4",
         "Highest blast radius; mistakes costly and hard to undo; cross-domain reasoning required"],
        ["code",
         "Backend, platform, DB, integration, infra, release, frontend lead",
         "Forge · Bedrock · Shift · Bridge · Anchor · Blaze · Helm · Nova",
         "Sonnet", "GPT-5.3-codex",
         "Strong coding and tool use; doesn't need full flagship reasoning"],
        ["qa",
         "Permission/persona testing, visual & accessibility (often multimodal)",
         "Scout · Prism · Lens",
         "Sonnet→Opus", "GPT-5.4",
         "Careful boundary testing + image understanding"],
        ["balanced",
         "Product specs, docs, content, routine design, lite-triage Aria",
         "Vera · Sage · Quill · Scribe · Beacon · Pixel",
         "Haiku", "GPT-5-mini",
         "Well-scoped, clear reasoning — cheap and fast is enough"],
        ["fast",
         "High-volume browser/QA exploration, cheap iteration",
         "Rover",
         "Haiku", "GPT-5-mini",
         "Many cheap turns; no deep reasoning per step needed"],
        ["research",
         "Market & competitor research, AI-search visibility (long-context)",
         "Pulse · Signal",
         "Haiku", "GPT-5-mini",
         "Reading/summarising at volume; cheapest tier that reads long contexts"],
    ]
    tier_styled = [[Paragraph(c, ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2))
                    for c in tier_rows[0]]]
    tier_colors_map = {
        "deep": ACCENT, "code": BLUE, "qa": YELLOW,
        "balanced": GREEN, "fast": colors.HexColor("#0891b2"),
        "research": colors.HexColor("#a78bfa"),
    }
    for row in tier_rows[1:]:
        tc = tier_colors_map.get(row[0], MUTED)
        tier_styled.append([
            Paragraph(f"<font color='{tc.hexval()}'><b>{row[0]}</b></font>", styles["muted"]),
            Paragraph(row[1], styles["muted"]),
            Paragraph(row[2], styles["muted"]),
            Paragraph(f"<font color='{tc.hexval()}'>{row[3]}</font>", styles["muted"]),
            Paragraph(row[4], styles["muted"]),
            Paragraph(row[5], styles["muted"]),
        ])
    tier_table = make_dark_table(tier_styled,
                                 [16*mm, 35*mm, 40*mm, 18*mm, 22*mm,
                                  CONTENT_W - 131*mm])
    story.append(tier_table)
    story.append(Spacer(1, 3 * mm))

    # Haiku vs Opus comparison
    story += sub_header("Haiku vs Opus — The Practical Rule", styles)

    hv_data = [
        ["Goes to Haiku (small / balanced–fast–research)", "Goes to Opus (deep)"],
        [
            Paragraph(
                "• Fix a typo, update homepage copy, bump the changelog\n"
                "• Docs, release notes, content, routine product write-ups\n"
                "• Bulk QA exploration and market/AI-visibility research\n"
                "• <b>Aria herself, when the request is light and low-risk</b> (lite triage)",
                ParagraphStyle("hv", fontName="Helvetica", fontSize=7.5, textColor=TEXT,
                               leading=12, leftIndent=4)
            ),
            Paragraph(
                "• Orchestrating anything non-trivial; architecture and RBAC/identity design\n"
                "• Security reviews; data migration design; elite homepage/UX surfaces\n"
                "• <b>Aria, when the request is risky, ambiguous, or involves auth/payments/schema</b>\n"
                "• Production/destructive actions; refactors; cross-cutting changes",
                ParagraphStyle("hv2", fontName="Helvetica", fontSize=7.5, textColor=TEXT,
                               leading=12, leftIndent=4)
            ),
        ],
    ]
    hv_table = Table(hv_data, colWidths=[CONTENT_W / 2, CONTENT_W / 2])
    hv_table.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (0, 0), colors.Color(0.388, 0.4, 0.945, alpha=0.15)),
        ("BACKGROUND",    (1, 0), (1, 0), colors.Color(0.388, 0.4, 0.945, alpha=0.25)),
        ("BACKGROUND",    (0, 1), (0, 1), SURFACE),
        ("BACKGROUND",    (1, 1), (1, 1), SURFACE2),
        ("TEXTCOLOR",     (0, 0), (0, 0), ACCENT2),
        ("TEXTCOLOR",     (1, 0), (1, 0), WHITE),
        ("FONTNAME",      (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE",      (0, 0), (-1, 0), 8),
        ("ALIGN",         (0, 0), (-1, 0), "CENTER"),
        ("TOPPADDING",    (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING",   (0, 0), (-1, -1), 8),
        ("BOX",           (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBELOW",     (0, 0), (-1, 0), 0.5, BORDER),
        ("LINEBEFORE",    (1, 0), (1, -1), 0.5, BORDER),
    ]))
    story.append(hv_table)
    story.append(Spacer(1, 3 * mm))

    # Lite triage sub-section
    lt_rows = [
        ["Signal", "Classification", "Model tier"],
        ["Auth, security, RBAC, tenancy, payments, migration, destructive/production, architecture/refactor",
         "High-risk", "deep → Opus"],
        ["Typo, copy, docs, rename, version bump, dependency update, lint/format, changelog",
         "Low-risk", "lite → Haiku-class"],
        ["Ambiguous or unclear", "No clear signal",
         "deep → Opus (never under-power by guessing)"],
    ]
    lt_styled = [[Paragraph(c, ParagraphStyle("lth", fontName="Helvetica-Bold", fontSize=7, textColor=ACCENT2))
                  for c in lt_rows[0]]]
    for row in lt_rows[1:]:
        tier_c = RED if "deep" in row[2] else (GREEN if "lite" in row[2] else YELLOW)
        lt_styled.append([
            Paragraph(row[0], ParagraphStyle("ltb", fontName="Helvetica", fontSize=7,
                                             textColor=MUTED, leading=10)),
            Paragraph(row[1], ParagraphStyle("ltc", fontName="Helvetica", fontSize=7,
                                             textColor=MUTED, leading=10)),
            Paragraph(f"<font color='{tier_c.hexval()}'><b>{row[2]}</b></font>",
                      ParagraphStyle("ltd", fontName="Helvetica-Bold", fontSize=7,
                                     textColor=tier_c, leading=10)),
        ])
    lt_table = make_dark_table(lt_styled, [75*mm, 30*mm, CONTENT_W - 105*mm])

    # Keep just the heading + intro together (they must not be separated); table flows freely
    story.append(KeepTogether([
        Spacer(1, 2 * mm),
        Paragraph(
            "Lite Triage — Cost Control on Aria Herself",
            ParagraphStyle("lt_h", fontName="Helvetica-Bold", fontSize=13, textColor=ACCENT2,
                           spaceAfter=3, spaceBefore=2, leading=17)
        ),
        Paragraph(
            "By default Aria is a <font color='#6366f1'>deep</font>-tier agent — orchestration is "
            "high-leverage. But not every request needs that. "
            "<font color='#10b981'>scripts/triage_tier.py</font> classifies each request "
            "automatically — if a lite-triaged task turns out risky, Aria re-triages at deep:",
            ParagraphStyle("lt_body", fontName="Helvetica", fontSize=8, textColor=TEXT,
                           spaceAfter=3, spaceBefore=2, leading=12, alignment=TA_JUSTIFY)
        ),
        Spacer(1, 1 * mm),
        lt_table,
    ]))
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph(
        "Only Aria is affected by lite triage — specialist agents always run on the tier their role requires.",
        ParagraphStyle("lt_note", fontName="Helvetica", fontSize=7, textColor=MUTED, leading=10)
    ))

    story.append(NextPageTemplate("governance"))
    story.append(PageBreak())

    # ── 07 GOVERNANCE & TRUST ─────────────────────────────────────────────
    story += section_header(7, "Governance & Trust", styles)
    story.append(Paragraph(
        "The fleet is built for organisations where correctness, security, and auditability are "
        "non-negotiable. Every rule is injected into agent context; the most critical five are "
        "<font color='#818cf8'>alwaysApply: true</font> — loaded in every session regardless of task type.",
        styles["body"]
    ))
    story.append(Spacer(1, 2 * mm))

    gov_principles = [
        ("Single point of contact", ACCENT,
         "Users and agents route through Aria. An agent handed a task directly by the user "
         "records it and gives it to Aria — it does not start."),
        ("Permission brokering", YELLOW,
         "Agents never self-grant rights. They file scripts/request_permission.sh; Aria decides "
         "via scripts/aria_permissions.py. Default is deny. Every decision is written to the task's "
         "permission ledger."),
        ("No self-approval", RED,
         "No agent approves its own implementation, security remediation, or release. QA and "
         "security are always independent roles."),
        ("Capability gaps filled, not faked", GREEN,
         "Missing agent → new_agent.py (auto-registers it). Missing skill → new_skill.py. "
         "Missing tool → add_tool.py. Aria never improvises around a missing capability."),
        ("Script-first, everything tested", BLUE,
         "Every repeated workflow is a script. Tests run through scripts/e2e_test.sh — never "
         "ad-hoc commands. Working scripts are not modified; they are extended."),
        ("Token economy", colors.HexColor("#a78bfa"),
         "Prefer the context brief, code graph, and scripts over re-deriving. Keep outputs terse. "
         "Reserve flagships for work that genuinely needs them."),
    ]

    for name, col, desc in gov_principles:
        gp_data = [[
            Paragraph(f"<font color='{col.hexval()}'>■</font>",
                      ParagraphStyle("gi", fontName="Helvetica-Bold", fontSize=11,
                                     textColor=col, alignment=TA_CENTER)),
            Paragraph(f"<b><font color='{col.hexval()}'>{name}</font></b><br/>"
                      f"<font color='#94a3b8'>{desc}</font>",
                      ParagraphStyle("gd", fontName="Helvetica", fontSize=8,
                                     leading=12, textColor=TEXT)),
        ]]
        gp_t = Table(gp_data, colWidths=[8 * mm, CONTENT_W - 8 * mm])
        gp_t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(gp_t)

    # Permissions table — appears directly after governance principles (before rules)
    perm_rows = [
        ["Role group", "Repo", "Code write", "Merge", "Deploy"],
        ["Aria · architects · QA · security", "read", "deny", "deny", "deny"],
        ["Implementation agents",             "scoped write", "own worktree", "deny", "deny"],
        ["Integration manager",               "branch write", "—", "PR only", "deny"],
        ["Release manager",                   "read", "—", "human-approved", "deny"],
        ["Human owner",                       "admin", "allow", "allow", "allow"],
    ]
    perm_styled = [[Paragraph(c, ParagraphStyle("ph", fontName="Helvetica-Bold", fontSize=7, textColor=ACCENT2))
                    for c in perm_rows[0]]]
    for row in perm_rows[1:]:
        perm_styled.append([
            Paragraph(row[0], ParagraphStyle("pn", fontName="Helvetica", fontSize=7, textColor=TEXT, leading=10)),
            Paragraph(row[1], ParagraphStyle("pr", fontName="Helvetica", fontSize=7, textColor=MUTED, leading=10)),
            Paragraph(row[2], ParagraphStyle("pd", fontName="Helvetica-Bold", fontSize=7,
                                             textColor=RED if row[2] == "deny" else (GREEN if row[2] == "allow" else MUTED),
                                             leading=10)),
            Paragraph(row[3], ParagraphStyle("pm", fontName="Helvetica", fontSize=7,
                                             textColor=RED if row[3] == "deny" else (GREEN if row[3] == "allow" else MUTED),
                                             leading=10)),
            Paragraph(row[4], ParagraphStyle("pp", fontName="Helvetica", fontSize=7,
                                             textColor=RED if row[4] == "deny" else (GREEN if row[4] == "allow" else MUTED),
                                             leading=10)),
        ])
    perm_table = make_dark_table(perm_styled,
                                 [50*mm, 25*mm, 25*mm, 25*mm, CONTENT_W - 125*mm])

    story.append(KeepTogether([
        Spacer(1, 3 * mm),
        Paragraph(
            "Permission Model — Default Deny",
            ParagraphStyle("perm_h", fontName="Helvetica-Bold", fontSize=13, textColor=ACCENT2,
                           spaceAfter=3, spaceBefore=2, leading=17)
        ),
        perm_table,
        Spacer(1, 2 * mm),
        Paragraph(
            "Mandatory human approval is always required for: auth changes, RBAC/tenant changes, "
            "financial actions, destructive bulk operations, production data migrations, "
            "AI/automation tool permission changes, and production deployments.",
            ParagraphStyle("perm_note", fontName="Helvetica", fontSize=7, textColor=MUTED,
                           leading=10, spaceAfter=0)
        ),
    ]))

    story.append(Spacer(1, 3 * mm))
    story += sub_header("The 20 Rules — Always in Force", styles)

    rules_data = [
        ["#", "Rule", "Always", "Purpose"],
        ["00", "constitution",              "✅", "Non-negotiable engineering principles"],
        ["03", "security-rbac",             "✅", "Authorization requirements for all code"],
        ["17", "agent-resilience",          "✅", "Warm-start, scope lock, checkpoints, heartbeat"],
        ["18", "collaboration",             "✅", "Hub-and-spoke vs peer consultation"],
        ["19", "control-plane",             "✅", "Control signal polling protocol"],
        ["20", "fleet-governance",          "✅", "Aria sole contact, permission brokering, capability gaps, script-first"],
        ["21", "runtime-and-model-economy", "✅", "Run on any runtime; cheapest capable model; token economy"],
        ["01", "orchestration",             "—",  "Task decomposition, handoffs, escalation protocol"],
        ["05", "testing-evidence",          "—",  "Test and evidence requirements"],
        ["08", "database-migrations",       "—",  "Safe expand-migrate-contract protocol (expand → migrate → contract)"],
    ]
    rules_styled = [[Paragraph(c, ParagraphStyle("rh", fontName="Helvetica-Bold", fontSize=7, textColor=ACCENT2))
                     for c in rules_data[0]]]
    for row in rules_data[1:]:
        always_c = GREEN if row[2] == "✅" else MUTED
        rules_styled.append([
            Paragraph(f"<font color='#818cf8'>{row[0]}</font>",
                      ParagraphStyle("rn", fontName="Helvetica", fontSize=7, textColor=ACCENT2, leading=10)),
            Paragraph(row[1], ParagraphStyle("rc", fontName="Courier", fontSize=7,
                                             textColor=GREEN, leading=10)),
            Paragraph(f"<font color='{always_c.hexval()}'>{row[2]}</font>",
                      ParagraphStyle("ra", fontName="Helvetica-Bold", fontSize=7.5,
                                     textColor=always_c, alignment=TA_CENTER, leading=10)),
            Paragraph(row[3], ParagraphStyle("rd", fontName="Helvetica", fontSize=7,
                                             textColor=MUTED, leading=10)),
        ])
    rules_table = make_dark_table(rules_styled, [10*mm, 44*mm, 14*mm, CONTENT_W - 68*mm])
    story.append(rules_table)

    story.append(NextPageTemplate("cando"))
    story.append(PageBreak())

    # ── 08 WHAT IT CAN DO FOR YOU ─────────────────────────────────────────
    story += section_header(8, "What It Can Do For You", styles)
    story.append(Paragraph(
        "You bring a goal; Aria turns it into a planned, reviewed, evidence-backed result. "
        "Here are five real example asks and what the fleet delivers.",
        styles["body"]
    ))
    story.append(Spacer(1, 4 * mm))

    use_cases = [
        (
            "@aria add permission-aware saved filters to the boards module",
            GREEN,
            "Feature end-to-end",
            ["Atlas designs the contract", "Forge builds the API", "Nova builds the UI",
             "Scout + Prism run functional and RBAC QA", "Shield reviews auth",
             "Scribe writes docs", "Helm validates the release gate"],
            "Shipped: tested, secured, documented, release-ready — in one orchestrated run.",
        ),
        (
            "@aria our checkout p95 latency regressed this week — find and fix it",
            RED,
            "Production fix",
            ["Aria reads the code graph for the impact radius",
             "Blaze profiles and isolates the regression",
             "Forge patches the bottleneck",
             "Scout runs regression tests",
             "Shield verifies no security surface change",
             "Helm gates the release"],
            "Shipped: root cause identified, fixed, tested, and cleared for deploy.",
        ),
        (
            "@aria a CVE was reported in our auth dependency — triage and remediate safely",
            YELLOW,
            "Security hardening",
            ["Shield triages the CVE and blast radius",
             "Cipher redesigns the affected auth flow if needed",
             "Forge patches, Shift migrates if schema change required",
             "Prism retests all 20 RBAC personas",
             "Shield performs independent re-review",
             "Helm gates the release with security sign-off"],
            "Shipped: vulnerability closed, RBAC matrix re-validated, audit trail complete.",
        ),
        (
            "@aria migrate the users table to add multi-tenant org isolation",
            ACCENT,
            "Safe data migration",
            ["Nexus models the new schema",
             "Shift uses expand-migrate-contract with forward validation and rollback",
             "Volume-test evidence generated before any production touch",
             "Cipher verifies tenant isolation",
             "Shield reviews for data-exposure risk",
             "Human approval required before production run"],
            "Shipped: zero-downtime migration with rollback plan, isolation verified.",
        ),
        (
            "@aria design and ship a homepage that explains the product to enterprise buyers",
            colors.HexColor("#c2410c"),
            "Public surface growth",
            ["Apex runs Lumis's full 6-step design process + homepage narrative arc",
             "Beacon + Trace handle SEO structure and technical implementation",
             "Lens audits accessibility",
             "Signal checks AI-search visibility",
             "Rover tests the full page in a real browser"],
            "Shipped: conversion-optimised homepage, SEO-complete, accessible, AI-visible.",
        ),
    ]

    for ask, col, label, squad_steps, outcome in use_cases:
        uc_data = [[
            Paragraph(f"<font color='{col.hexval()}'><b>{label}</b></font>",
                      ParagraphStyle("ul", fontName="Helvetica-Bold", fontSize=8,
                                     textColor=col)),
            Paragraph(f"<font color='#10b981'><b>→</b></font>  {outcome}",
                      ParagraphStyle("uo", fontName="Helvetica", fontSize=8,
                                     textColor=TEXT, leading=12)),
        ]]
        ask_row = [[
            Paragraph(f"<font color='{col.hexval()}'>❯</font>  "
                      f"<font color='#94a3b8' face='Courier'>{ask}</font>",
                      ParagraphStyle("ua", fontName="Courier", fontSize=7.5,
                                     textColor=MUTED, leading=12)),
            Paragraph("  ·  ".join(squad_steps),
                      ParagraphStyle("us", fontName="Helvetica", fontSize=7,
                                     textColor=MUTED, leading=10)),
        ]]

        outer_data = [
            [Paragraph(f"<font color='{col.hexval()}'><b>{label}</b></font>",
                       ParagraphStyle("ul2", fontName="Helvetica-Bold", fontSize=9, textColor=col))],
            [Paragraph(f"<font face='Courier' color='#94a3b8'>{ask}</font>",
                       ParagraphStyle("ua2", fontName="Courier", fontSize=8, textColor=MUTED, leading=12))],
            [Paragraph("Squad: " + "  ·  ".join(squad_steps),
                       ParagraphStyle("us2", fontName="Helvetica", fontSize=7, textColor=MUTED, leading=11))],
            [Paragraph(f"<font color='#10b981'>✓</font>  <b>{outcome}</b>",
                       ParagraphStyle("uo2", fontName="Helvetica", fontSize=8.5, textColor=TEXT, leading=13))],
        ]
        uc_t = Table(outer_data, colWidths=[CONTENT_W])
        uc_t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (0, 0), 8),
            ("TOPPADDING", (0, 1), (-1, -2), 3),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
            ("LINEBEFORE", (0, 0), (0, -1), 3, col),
            ("ROUNDCORNERS", (0, 0), (-1, -1), 4),
            ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ]))
        story.append(uc_t)
        story.append(Spacer(1, 3 * mm))

    story.append(Spacer(1, 2 * mm))
    story.append(SectionDivider(CONTENT_W, BORDER))

    # What you get back — keep together so bullets don't orphan
    deliverable_style = ParagraphStyle("del", fontName="Helvetica", fontSize=8.5,
                                       textColor=TEXT, spaceAfter=2, spaceBefore=1,
                                       leading=13, leftIndent=12)
    def del_bullet(txt):
        return Paragraph(
            f"<font color='#818cf8'>▸</font>  {txt}", deliverable_style
        )

    story.append(KeepTogether([
        Spacer(1, 2 * mm),
        Paragraph(
            "What You Get Back",
            ParagraphStyle("wygb_h", fontName="Helvetica-Bold", fontSize=13, textColor=ACCENT2,
                           spaceAfter=3, spaceBefore=2, leading=17)
        ),
        Paragraph(
            "For every task, under <font color='#10b981'>.project/tasks/&lt;TASK-ID&gt;/</font>:",
            ParagraphStyle("wygb_b", fontName="Helvetica", fontSize=8.5, textColor=TEXT,
                           spaceAfter=4, spaceBefore=2, leading=13)
        ),
        del_bullet("<b>triage.md</b> — the single testable outcome and impact radius"),
        del_bullet("<b>orchestration-plan.md</b> — dependency graph, gate table, worktree ownership, model/cost plan"),
        del_bullet("<b>Per-agent completion reports</b> — status, files changed, tests run, evidence, rollback"),
        del_bullet("<b>security-review.md</b> — independent threat and authorization review"),
        del_bullet("<b>release-checklist.md</b> — Helm's gate-by-gate sign-off  ·  <b>cost-plan.md</b> — which model ran each role"),
    ]))

    story.append(NextPageTemplate("dashboard"))
    story.append(PageBreak())

    # ── 09 COMMAND-CENTRE DASHBOARD ───────────────────────────────────────
    story += section_header(9, "Command-Centre Dashboard", styles)
    story.append(Paragraph(
        "The live dashboard provides real-time visibility into the entire fleet — "
        "which agents are active, what tasks are in flight, the knowledge graph, "
        "and the live code dependency graph. Launch with "
        "<font color='#10b981'>bash scripts/launch_dashboard.sh</font>.",
        styles["body"]
    ))
    story.append(Spacer(1, 3 * mm))

    # Full-width dashboard recreation
    dash_height = 180
    story.append(CommandCentreDashboard(CONTENT_W, dash_height))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        "Command-centre dashboard — live orchestration view. Auto-refreshes every 10 seconds "
        "from the API server on :7432.",
        styles["caption"]
    ))
    story.append(Spacer(1, 3 * mm))

    # Three tabs description
    tabs_data = [
        ["Tab", "Content"],
        ["Orchestration",
         "Aria as a glowing hub with active agents arranged around it. Agent cards show "
         "name, model, status, runtime, and token count. Task strip at the bottom shows "
         "risk level and escalation flags."],
        ["Memory",
         "Mnemo's knowledge graph. Overview of graph nodes, past decisions Sage recorded, "
         "learned patterns from completion reports, and per-product knowledge files as "
         "Mnemo populates them."],
        ["Code Graph",
         "D3.js force-directed spider web of the codebase. Blue = file, green = function, "
         "orange = API route, red = API call, purple = component. Click any node to "
         "highlight its connections. Rebuilds automatically every 60 seconds."],
    ]
    tabs_styled = [[Paragraph(c, ParagraphStyle("tbh", fontName="Helvetica-Bold", fontSize=7.5, textColor=ACCENT2))
                    for c in tabs_data[0]]]
    for row in tabs_data[1:]:
        tabs_styled.append([
            Paragraph(f"<b><font color='#818cf8'>{row[0]}</font></b>", styles["muted"]),
            Paragraph(row[1], styles["muted"]),
        ])
    tabs_table = make_dark_table(tabs_styled, [30 * mm, CONTENT_W - 30 * mm])
    story.append(tabs_table)

    story.append(NextPageTemplate("closing"))
    story.append(PageBreak())

    # ── 10 CLOSING / CALL TO ACTION ───────────────────────────────────────
    # Full dark closing page
    story += section_header(10, "Get Started", styles)
    story.append(Spacer(1, 6 * mm))

    # Large CTA
    cta_data = [[
        Paragraph(
            "Type  <font color='#10b981'>@aria &lt;your goal&gt;</font>  and the fleet does the rest.",
            ParagraphStyle("bigcta",
                fontName="Helvetica-Bold", fontSize=16, textColor=WHITE,
                alignment=TA_CENTER, leading=22)
        )
    ]]
    cta_t = Table(cta_data, colWidths=[CONTENT_W])
    cta_t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), SURFACE2),
        ("TOPPADDING", (0, 0), (-1, -1), 20),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 20),
        ("LEFTPADDING", (0, 0), (-1, -1), 16),
        ("RIGHTPADDING", (0, 0), (-1, -1), 16),
        ("BOX", (0, 0), (-1, -1), 2, ACCENT),
        ("ROUNDCORNERS", (0, 0), (-1, -1), 6),
    ]))
    story.append(cta_t)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph(
        "The fleet is project-agnostic. Drop it into any repository, describe your project "
        "in AGENTS.md and .project/knowledge/, and you have a 30-agent, governed, model-aware "
        "engineering organisation from day one.",
        ParagraphStyle("closing_body", fontName="Helvetica", fontSize=9, textColor=TEXT,
                       alignment=TA_CENTER, leading=14)
    ))
    story.append(Spacer(1, 4 * mm))

    # Quick start steps
    qs_steps = [
        ("1", "Copy the package into your repo",
         "cp -R .cursor .project scripts docker AGENTS.md /path/to/your-repo/"),
        ("2", "Set up model IDs for your runtime",
         "bash scripts/setup_model_routing.sh"),
        ("3", "Validate the package",
         "python3 scripts/validate_agent_package.py"),
        ("4", "Create your first task",
         "python3 scripts/new_task.py TASK-1001 \"Your task title\""),
        ("5", "Launch the dashboard and summon Aria",
         "bash scripts/launch_dashboard.sh\n@aria <your goal>"),
    ]

    for num, title, cmd in qs_steps:
        qs_data = [[
            Paragraph(num, ParagraphStyle("qn", fontName="Helvetica-Bold", fontSize=14,
                                          textColor=ACCENT, alignment=TA_CENTER)),
            Paragraph(f"<b>{title}</b><br/>"
                      f"<font face='Courier' color='#10b981'>{cmd}</font>",
                      ParagraphStyle("qd", fontName="Helvetica", fontSize=8.5,
                                     leading=14, textColor=TEXT)),
        ]]
        qs_t = Table(qs_data, colWidths=[10 * mm, CONTENT_W - 10 * mm])
        qs_t.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BACKGROUND", (0, 0), (-1, -1), SURFACE),
            ("LINEBELOW", (0, 0), (-1, -1), 0.3, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (1, 0), (1, 0), 10),
        ]))
        story.append(qs_t)

    story.append(Spacer(1, 6 * mm))
    story.append(SectionDivider(CONTENT_W, BORDER))
    story.append(Spacer(1, 4 * mm))

    # Final signature line
    story.append(Paragraph(
        "Aria's Agent Fleet  ·  30 agents  ·  20 rules  ·  12 skills  ·  35 scripts  ·  "
        "./fleet + make  ·  Cursor  ·  Claude Code  ·  Codex  ·  Kimi",
        ParagraphStyle("sig", fontName="Helvetica", fontSize=7.5, textColor=MUTED,
                       alignment=TA_CENTER, leading=11)
    ))

    # ── BUILD ──────────────────────────────────────────────────────────────
    doc.build(story)
    print(f"[build_leadership_pdf] PDF written to: {output_path}")
    return output_path


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "Arias-Agent-Fleet-Leadership-Brief.pdf"
    build_pdf(out)
