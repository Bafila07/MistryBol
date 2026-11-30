"""Generate MistryBol's ten-slide, text-selectable Round 2 pitch PDF."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.utils import simpleSplit

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'MistryBol_Pitch_Deck.pdf'
W, H = 792, 445.5  # 11 x 6.1875 inches
INK, BLUE, GREEN = '#0F172A', '#1D4ED8', '#059669'
MUTED, BG, BORDER = '#475569', '#F8FAFC', '#CBD5E1'

slides = [
 ('MistryBol', 'Voice job cards for Bharat\'s neighborhood garages', [
  ('THE IDEA', 'A mechanic speaks a repair in Hinglish or Hindi. MistryBol turns it into a structured job card, reads back a short rupee confirmation, and prepares an itemized WhatsApp estimate.'),
  ('WHY NOW', 'The repair bay is a voice environment: hands are occupied, work is interrupted often, and small parts can disappear from the final bill. A fast spoken record helps preserve the estimate at the moment of inspection.'),
  ('ROUND 2 PROTOTYPE', 'React + FastAPI + SQLite run on one Docker port, 3000. Core job-card actions require no API keys. Voice recognition depends on browser support; text and one-tap commands provide a reliable demo path.'),
  ('CATEGORY', 'Scaler x Wispr Flow Hackathon | Livelihoods & Small Business | Built for mechanics who already communicate through spoken Hindi, Hinglish, and WhatsApp.')]),
 ('The problem', 'A repair starts with work, not a form', [
  ('HANDS ARE BUSY', 'Mechanics hold tools and inspect greasy, oily components. Moving from the vehicle to a keyboard interrupts the physical flow and pushes record-keeping to the end of the day.'),
  ('CHARGES GO MISSING', 'A spark plug, washer, cable, or oil top-up may be added mid-repair but forgotten at billing. The financial loss varies by workshop; the product is designed to capture these additions when they happen.'),
  ('PICKUP DISPUTES', 'A spoken estimate is easy to remember differently. A timestamped itemized job card and shareable quote establish what was proposed before pickup.'),
  ('LANGUAGE FRICTION', 'Many tools begin with English forms and catalog navigation. The target user naturally says a customer name, bike model, part, and rupee amount in one Hinglish or Hindi sentence.')]),
 ('The voice workflow', 'One repair, from inspection to customer quote', [
  ('1  SPEAK OR TYPE', '"Ramesh ji ki Splendor, clutch plate aur engine oil, estimate 1850." The mechanic can use the browser microphone, Wispr dictation in the text field, keyboard input, or sample chips.'),
  ('2  SEE THE CARD', 'The command route extracts a customer, canonical vehicle, recognized parts, amount, and status. A new Diagnosed card appears as soon as the API responds; audio does not block rendering.'),
  ('3  HEAR AND CORRECT', 'A short Hindi reply announces the amount. The user can confirm, add a part, update a total, mark ready, or undo. Tapping the orb or typing interrupts current speech.'),
  ('4  SHARE THE ESTIMATE', 'The app formats line items, total, and status in a receipt preview. Copy it or open a wa.me link with a customer number. The mechanic reviews and sends the message.')]),
 ('Target customer and market', 'A large category; workshop counts need field validation', [
  ('PRIMARY USER', 'Independent 1-4 bay motorcycle and multi-brand garage owners, often working directly on repairs. They already use Android phones and WhatsApp, but have little time for multi-step data entry.'),
  ('TAM - WORKING ESTIMATE', 'Model 1.5 million independent workshops in India as an initial opportunity ceiling. This is a planning assumption, not a verified national workshop census. Vehicle registrations indicate a broad repair base, not workshop adoption.'),
  ('SAM - WORKING ESTIMATE', 'Model 600,000 urban and semi-urban workshops with usable smartphones and WhatsApp access. Validate through distributor lists, local cluster surveys, and pilot conversion before using this as an investor-grade figure.'),
  ('SOM - TARGET', '15,000 active workshops across ten city clusters in 12-18 months is an ambition. At 25% Pro conversion and Rs 199/month, annualized subscription revenue would be about Rs 89.6 lakh, not Rs 3.58 crore.'),
  ('REFERENCE', 'India Vahan public dashboard: analytics.parivahan.gov.in/analytics/publicdashboard/vahan. TAM, SAM, and conversion figures above are MistryBol scenarios, not Vahan estimates.')]),
 ('Product architecture', 'One port, local data, clear failure paths', [
  ('FRONTEND', 'React 18, Vite, and Tailwind serve a 460 px daylight workshop UI. The same command path handles live speech, typed input, Wispr dictation, and one-tap sample commands.'),
  ('BACKEND', 'FastAPI routes commands to deterministic Hindi-script normalization, automotive aliases, Indian numeral parsing, and customer/vehicle resolution. SQLite stores cards and a 25-step snapshot undo history.'),
  ('VOICE OUTPUT', 'An optional edge-tts endpoint requests hi-IN-SwaraNeural audio. If the online service fails, the browser speechSynthesis fallback reads the short reply. Card creation is independent of either audio path.'),
  ('DEPLOYMENT', 'A two-stage Docker build compiles React and serves it from FastAPI on port 3000. No .env file or secret key is required for the API, parser, SQLite, or sample command flow.')]),
 ('Dependencies and risks', 'Voice quality varies; core records remain available', [
  ('BROWSER SPEECH', 'SpeechRecognition may use a browser-operated network service and may fail in privacy-focused browsers or noisy bays. Cost to MistryBol: no direct API bill. Mitigation: typed/Wispr input and sample chips use the same command endpoint.'),
  ('EDGE NEURAL TTS', 'edge-tts offers an online Hindi voice without an API key; service availability and terms can change. Cost is currently no direct billed API charge. Mitigation: six-second server timeout and browser speechSynthesis fallback.'),
  ('CLOUD ASR / LLM', 'Sarvam or OpenAI keys are optional configuration signals today; no cloud inference integration is shipped. Future regional-language upgrade costs and margins require provider quotes and measured usage.'),
  ('WHATSAPP', 'wa.me opens a customer-directed share flow without a paid messaging API. It is not automatic delivery. WhatsApp Business automation would introduce template, policy, and per-message costs; evaluate only after pilot demand.')]),
 ('Go-to-market', 'Start in dense garage clusters', [
  ('MONTHS 1-3 | PILOT', 'Recruit a small group of roadside mechanics and spare-parts dealers in one cluster. Observe live repair-bay commands, measure transcription failure, and verify whether itemized estimates reduce forgotten charges.'),
  ('MONTHS 3-6 | DISTRIBUTION', 'Give dealers and oil distributors a simple demo and QR onboarding card. Their delivery routes already visit local garages; test conversion and retention rather than assuming near-zero acquisition cost.'),
  ('MONTHS 6-12 | EXPAND', 'Repeat in nearby markets and mechanic associations once week-four active use is proven. Workshops should be able to onboard in minutes with their own phone and sample voice commands.'),
  ('MEASURES', 'Track cards per active workshop, share rate, added parts, correction rate, approval rate, weekly retention, and time saved. Gate expansion on observed usage and customer trust.')]),
 ('Business model', 'Pricing hypothesis for small workshops', [
  ('FREE', 'Proposed Rs 0/month tier: a limited number of local job cards, voice and text commands, history, spoken confirmations, and manual wa.me estimate sharing.'),
  ('PRO', 'Proposed Rs 199/month or Rs 1,999/year: more cards plus future cloud backup, invoices, reminders, and regional packs. These paid features are roadmap items, not available in the present prototype.'),
  ('REVENUE SCENARIO', 'At 15,000 active shops and 25% paid conversion, 3,750 x Rs 199 x 12 = Rs 89.55 lakh annualized subscription revenue. Reaching Rs 3.58 crore would require a different price or conversion mix.'),
  ('COST DISCIPLINE', 'Local parsing and SQLite avoid per-command model costs. Neural TTS and browser speech availability carry reliability risk. Cloud ASR, hosting, support, and payment costs must be measured in a pilot before claiming gross margin.')]),
 ('Differentiation', 'Built around the moment of repair', [
  ('PAPER AND MEMORY', 'No software cost, but parts can be forgotten and prior estimates are hard to verify. MistryBol makes an itemized record while the mechanic is still at the vehicle.'),
  ('GENERAL LEDGERS', 'Bookkeeping apps handle payments and balances well. MistryBol focuses on a different object: a vehicle-specific repair job with parts, status, spoken edits, and a customer estimate.'),
  ('GARAGE SOFTWARE', 'Established management systems can be rich in features but may require more form entry and setup than a one-person roadside bay wants. The precise competitive gap needs customer interviews.'),
  ('PRODUCT EDGE', 'Hindi/Hinglish command parsing, immediate visual feedback, hands-free correction, and WhatsApp sharing form a narrow workflow designed for independent Indian mechanics.')]),
 ('Prototype and next sprint', 'A working core with clear next tests', [
  ('WORKING NOW', 'Docker serves the web app and API on port 3000. Hindi and Hinglish commands create and edit SQLite cards; undo, status changes, receipt preview, typed input, voice interruption, and Hindi neural TTS fallback are implemented.'),
  ('VERIFIED', 'Nineteen backend tests passed; the React production build passed; a Docker HTTP check returned the UI and health response; a Hindi session command and neural audio request completed successfully.'),
  ('NEXT: FIELD RELIABILITY', 'Test actual microphones and background noise across several Android browsers and repair bays. Measure recognition errors, latency, false job creation, and whether corrections are understandable.'),
  ('NEXT: EXPANSION', 'Pilot regional vocabularies, UPI payment links, inventory tracking, cloud sync, and reminders only after the core job-card workflow is validated with mechanics.')]),
]

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FONT_DIR = Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('Georgia', str(FONT_DIR / 'Georgia.ttf')))
pdfmetrics.registerFont(TTFont('Georgia-Bold', str(FONT_DIR / 'Georgia Bold.ttf')))
pdfmetrics.registerFont(TTFont('Arial', str(FONT_DIR / 'Arial.ttf')))
pdfmetrics.registerFont(TTFont('Arial-Bold', str(FONT_DIR / 'Arial Bold.ttf')))

PAPER = '#F7F4EE'
DARK = '#20332D'
RUST = '#B65839'
SOFT = '#E8E1D4'
SECONDARY = '#40534C'

c = canvas.Canvas(str(OUTPUT), pagesize=(W,H), pageCompression=1)
c.setTitle('MistryBol | Round 2 Pitch Deck')
styles = {
 'body': ParagraphStyle('editorial-body', fontName='Arial', fontSize=11.45, leading=16.1, textColor=HexColor(DARK), alignment=TA_LEFT),
 'section': ParagraphStyle('editorial-section', fontName='Georgia-Bold', fontSize=13.2, leading=16.5, textColor=HexColor(DARK)),
 'note': ParagraphStyle('editorial-note', fontName='Arial', fontSize=9.25, leading=12, textColor=HexColor(SECONDARY)),
 'cover': ParagraphStyle('editorial-cover', fontName='Georgia', fontSize=18, leading=25, textColor=HexColor(DARK)),
}

def para(text, x, y, width, style):
    p = Paragraph(text.replace('&','&amp;'), style)
    _, height = p.wrap(width,1000)
    p.drawOn(c,x,y-height)
    return height

def label_case(text):
    out=text.title()
    for old,new in [('Tts','TTS'),('Asr','ASR'),('Llm','LLM'),('Whatsapp','WhatsApp'),('Tam','TAM'),('Sam','SAM'),('Som','SOM'),('Rs','Rs')]:
        out=out.replace(old,new)
    return out

def section(x, y, width, label, body, maxheight):
    c.setFillColor(HexColor(RUST));c.circle(x+3,y-8,3,fill=1,stroke=0)
    heading_h=para(label_case(label),x+15,y,width-15,styles['section'])
    body_h=para(body,x+15,y-heading_h-9,width-18,styles['body'])
    used=heading_h+9+body_h
    if used>maxheight:
        raise ValueError(f'Section {label} overflow: {used:.1f} > {maxheight:.1f}')

def base(index,title,subtitle):
    c.setFillColor(HexColor(PAPER));c.rect(0,0,W,H,fill=1,stroke=0)
    c.setFillColor(HexColor(DARK));c.rect(0,0,9,H,fill=1,stroke=0)
    c.setFillColor(HexColor(RUST));c.setFont('Arial-Bold',9.2)
    c.drawString(42,H-33,'MISTRYBOL')
    c.setFillColor(HexColor(SECONDARY));c.setFont('Arial',9.2)
    c.drawRightString(W-42,H-33,f'SCALER x WISPR FLOW  /  ROUND 2  /  {index:02d}')
    c.setFillColor(HexColor(DARK));c.setFont('Georgia-Bold',26 if index>1 else 54)
    c.drawString(42,H-(82 if index>1 else 121),title)
    if index>1:
        c.setFillColor(HexColor(SECONDARY));c.setFont('Arial',12)
        c.drawString(42,H-102,subtitle)
        c.setStrokeColor(HexColor(SOFT));c.setLineWidth(1)
        c.line(42,H-115,W-42,H-115)
    c.setStrokeColor(HexColor(SOFT));c.line(42,32,W-42,32)
    c.setFont('Arial',8.5);c.setFillColor(HexColor(SECONDARY))
    c.drawString(42,17,'Voice job cards for neighborhood garages')
    c.drawRightString(W-42,17,f'{index} / 10')

for index,(title,subtitle,sections) in enumerate(slides,1):
    base(index,title,subtitle)
    if index==1:
        para(subtitle,42,H-147,690,styles['cover'])
        c.setFillColor(HexColor(RUST));c.rect(42,H-204,58,3,fill=1,stroke=0)
        top=H-224
        gap=32; colw=(W-84-gap)/2; rowh=91
        for j,(label,body) in enumerate(sections):
            row,col=divmod(j,2)
            x=42+col*(colw+gap);y=top-row*104
            section(x,y,colw,label,body,rowh)
            if row==0:
                c.setStrokeColor(HexColor(SOFT));c.line(x,y-95,x+colw,y-95)
    elif index in {3,6,7}:
        top=H-137
        rowh=69
        for j,(label,body) in enumerate(sections):
            y=top-j*73
            c.setFillColor(HexColor(RUST));c.setFont('Georgia-Bold',20)
            c.drawString(42,y-17,f'{j+1:02d}')
            heading_h=para(label_case(label),84,y-3,170,styles['section'])
            body_h=para(body,258,y-2,480,styles['body'])
            if body_h>rowh-4:raise ValueError(f'Slide {index} row {j+1} overflow')
            if j<3:
                c.setStrokeColor(HexColor(SOFT));c.line(42,y-rowh,W-42,y-rowh)
    else:
        note=sections[-1] if len(sections)==5 else None
        mains=sections[:-1] if note else sections
        top=H-139;gap=34;colw=(W-84-gap)/2
        rowh=126 if note else 135
        for j,(label,body) in enumerate(mains):
            row,col=divmod(j,2)
            x=42+col*(colw+gap);y=top-row*(rowh+19)
            section(x,y,colw,label,body,rowh-5)
            if row==0:
                c.setStrokeColor(HexColor(SOFT));c.line(x,y-rowh-7,x+colw,y-rowh-7)
        if note:
            c.setStrokeColor(HexColor(SOFT));c.line(42,68,W-42,68)
            para(note[0].title()+': '+note[1],42,60,W-84,styles['note'])
    c.showPage()
c.save()
print(OUTPUT)
