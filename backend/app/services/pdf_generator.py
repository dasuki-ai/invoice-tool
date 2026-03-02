from weasyprint import HTML
from jinja2 import Template
from ..models import Invoice, User
from datetime import date
import calendar

# Translation dictionary - B2B invoicing terminology
TRANSLATIONS = {
    'fi': {
        'invoice_title': 'LASKU',
        'from': 'Myyjä',
        'bill_to': 'Ostaja',
        'invoice_date': 'Laskun päivämäärä',
        'due_date': 'Eräpäivä',
        'invoice_number': 'Laskun numero',
        'period': 'Laskutuskausi',
        'description': 'Selite',
        'date': 'Pvm',
        'quantity': 'Määrä',
        'hours': 'h',
        'rate': 'á-hinta',
        'amount': 'Yhteensä',
        'subtotal': 'Välisumma',
        'services_total': 'Palvelut yhteensä',
        'other_items': 'Muut veloitukset',
        'vat': 'ALV',
        'total': 'Maksettava',
        'not_vat_liable': 'Ei arvonlisäveroa (AVL 3§, pienyritys)',
        'payment_info': 'Maksutiedot',
        'iban': 'IBAN',
        'reference': 'Viite',
        'notes': 'Lisätiedot',
        'generated': 'Tulostettu',
        'business_id': 'Y-tunnus',
        'services': 'Palvelut',
    },
    'en': {
        'invoice_title': 'INVOICE',
        'from': 'Seller',
        'bill_to': 'Buyer',
        'invoice_date': 'Invoice Date',
        'due_date': 'Due Date',
        'invoice_number': 'Invoice Number',
        'period': 'Billing Period',
        'description': 'Description',
        'date': 'Date',
        'quantity': 'Qty',
        'hours': 'h',
        'rate': 'Unit Price',
        'amount': 'Total',
        'subtotal': 'Subtotal',
        'services_total': 'Services Total',
        'other_items': 'Other Charges',
        'vat': 'VAT',
        'total': 'Amount Due',
        'not_vat_liable': 'No VAT (small business exemption)',
        'payment_info': 'Payment Information',
        'iban': 'IBAN',
        'reference': 'Reference',
        'notes': 'Notes',
        'generated': 'Printed',
        'business_id': 'Business ID',
        'services': 'Services',
    }
}

def get_text(key: str, language: str) -> str:
    """Get translated text based on language setting"""
    if language == 'both':
        fi = TRANSLATIONS['fi'].get(key, key)
        en = TRANSLATIONS['en'].get(key, key)
        if fi == en:
            return fi
        return f"{fi} / {en}"
    return TRANSLATIONS.get(language, TRANSLATIONS['fi']).get(key, key)

def format_currency_fi(amount: float) -> str:
    """Format currency in Finnish style (comma as decimal separator, € after)"""
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",") + " €"

def format_number_fi(number: float, decimals: int = 1) -> str:
    """Format number in Finnish style (comma as decimal separator)"""
    return f"{number:.{decimals}f}".replace(".", ",")

def get_month_name(period_month: str, language: str) -> str:
    """Get month name for period"""
    year, month = map(int, period_month.split("-"))
    month_names_fi = ['', 'Tammikuu', 'Helmikuu', 'Maaliskuu', 'Huhtikuu', 'Toukokuu', 
                      'Kesäkuu', 'Heinäkuu', 'Elokuu', 'Syyskuu', 'Lokakuu', 'Marraskuu', 'Joulukuu']
    month_names_en = ['', 'January', 'February', 'March', 'April', 'May', 
                      'June', 'July', 'August', 'September', 'October', 'November', 'December']
    
    if language == 'fi':
        return f"{month_names_fi[month]} {year}"
    elif language == 'en':
        return f"{month_names_en[month]} {year}"
    else:
        return f"{month_names_fi[month]} / {month_names_en[month]} {year}"

def get_day_name(d: date, language: str) -> str:
    """Get abbreviated day name"""
    days_fi = ['Ma', 'Ti', 'Ke', 'To', 'Pe', 'La', 'Su']
    days_en = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
    
    if language == 'fi':
        return days_fi[d.weekday()]
    elif language == 'en':
        return days_en[d.weekday()]
    else:
        return days_fi[d.weekday()]

INVOICE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Helvetica Neue', Arial, sans-serif;
            font-size: 10px;
            line-height: 1.4;
            color: #333;
            padding: 30px;
        }
        .header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 25px;
            padding-bottom: 15px;
            border-bottom: 2px solid #1e40af;
        }
        .invoice-title {
            font-size: 24px;
            font-weight: 700;
            color: #1e40af;
            letter-spacing: -0.5px;
        }
        .invoice-meta {
            font-size: 11px;
            color: #666;
            margin-top: 4px;
        }
        .from-info {
            text-align: right;
        }
        .from-name {
            font-size: 12px;
            font-weight: 600;
            color: #333;
        }
        .from-details {
            color: #666;
            margin-top: 3px;
            font-size: 9px;
        }
        .parties-section {
            display: flex;
            justify-content: space-between;
            margin-bottom: 20px;
        }
        .party-box {
            width: 48%;
        }
        .party-label {
            font-size: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #666;
            margin-bottom: 6px;
            font-weight: 600;
        }
        .party-name {
            font-size: 12px;
            font-weight: 600;
            color: #333;
        }
        .party-details {
            color: #555;
            margin-top: 3px;
            font-size: 9px;
        }
        .meta-section {
            display: flex;
            gap: 15px;
            margin-bottom: 20px;
        }
        .meta-box {
            background: #f8fafc;
            padding: 10px 14px;
            border-radius: 4px;
        }
        .meta-label {
            font-size: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #666;
            margin-bottom: 3px;
        }
        .meta-value {
            font-size: 11px;
            font-weight: 600;
            color: #333;
        }
        .meta-value.due-date {
            color: #dc2626;
        }
        .section-title {
            font-size: 11px;
            font-weight: 600;
            color: #1e40af;
            margin-bottom: 8px;
            padding-bottom: 4px;
            border-bottom: 1px solid #e5e7eb;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 15px;
        }
        th {
            background: #1e40af;
            color: white;
            padding: 8px 10px;
            text-align: left;
            font-weight: 600;
            font-size: 9px;
            text-transform: uppercase;
            letter-spacing: 0.3px;
        }
        th:first-child {
            border-radius: 4px 0 0 0;
        }
        th:last-child {
            border-radius: 0 4px 0 0;
            text-align: right;
        }
        th.center {
            text-align: center;
        }
        td {
            padding: 7px 10px;
            border-bottom: 1px solid #e5e7eb;
            font-size: 9px;
        }
        td.center {
            text-align: center;
        }
        td:last-child {
            text-align: right;
            font-weight: 500;
        }
        tr:last-child td {
            border-bottom: none;
        }
        .day-header {
            background: #f1f5f9;
            font-weight: 600;
        }
        .day-header td {
            padding: 5px 10px;
            font-size: 9px;
            color: #475569;
        }
        .entry-row td {
            padding-left: 20px;
            color: #555;
        }
        .day-total {
            font-weight: 600;
            color: #333;
        }
        .totals {
            display: flex;
            justify-content: flex-end;
            margin-bottom: 20px;
        }
        .totals-box {
            background: #f8fafc;
            padding: 14px 20px;
            border-radius: 4px;
            min-width: 200px;
        }
        .total-row {
            display: flex;
            justify-content: space-between;
            padding: 4px 0;
            font-size: 10px;
        }
        .total-row.subtotal {
            color: #666;
        }
        .total-row.vat {
            color: #666;
            border-bottom: 1px solid #ddd;
            padding-bottom: 8px;
            margin-bottom: 4px;
        }
        .total-row.grand-total {
            font-size: 14px;
            font-weight: 700;
            color: #1e40af;
        }
        .notes {
            background: #fefce8;
            border-left: 3px solid #eab308;
            padding: 10px 14px;
            margin-top: 15px;
            border-radius: 0 4px 4px 0;
        }
        .notes-title {
            font-weight: 600;
            margin-bottom: 3px;
            color: #854d0e;
            font-size: 9px;
        }
        .notes-content {
            color: #713f12;
            white-space: pre-wrap;
            font-size: 9px;
        }
        .payment-info {
            margin-top: 20px;
            padding: 14px;
            background: #f0fdf4;
            border-radius: 4px;
            border: 1px solid #bbf7d0;
        }
        .payment-title {
            font-weight: 600;
            color: #166534;
            margin-bottom: 6px;
            font-size: 10px;
        }
        .payment-details {
            color: #166534;
            font-size: 9px;
        }
        .payment-details strong {
            font-weight: 600;
        }
        .footer {
            margin-top: 25px;
            padding-top: 12px;
            border-top: 1px solid #e5e7eb;
            text-align: center;
            color: #999;
            font-size: 8px;
        }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <div class="invoice-title">{{ t.invoice_title }}</div>
            <div class="invoice-meta">{{ invoice.invoice_number }} • {{ period_name }}</div>
        </div>
        {% if user.business_name %}
        <div class="from-info">
            <div class="from-name">{{ user.business_name }}</div>
            <div class="from-details">
                {% if user.business_address %}{{ user.business_address | replace('\\n', '<br>') | safe }}<br>{% endif %}
                {% if user.business_id %}{{ t.business_id }}: {{ user.business_id }}{% endif %}
            </div>
        </div>
        {% endif %}
    </div>
    
    <div class="parties-section">
        <div class="party-box">
            <div class="party-label">{{ t.from }}</div>
            {% if user.business_name %}
            <div class="party-name">{{ user.business_name }}</div>
            <div class="party-details">
                {% if user.business_address %}{{ user.business_address | replace('\\n', '<br>') | safe }}<br>{% endif %}
                {% if user.business_id %}{{ t.business_id }}: {{ user.business_id }}{% endif %}
            </div>
            {% else %}
            <div class="party-name">{{ user.username }}</div>
            {% endif %}
        </div>
        <div class="party-box">
            <div class="party-label">{{ t.bill_to }}</div>
            <div class="party-name">{{ user.client_name or 'Client' }}</div>
            <div class="party-details">
                {% if user.client_address %}{{ user.client_address | replace('\\n', '<br>') | safe }}<br>{% endif %}
                {% if user.client_business_id %}{{ t.business_id }}: {{ user.client_business_id }}{% endif %}
            </div>
        </div>
    </div>
    
    <div class="meta-section">
        <div class="meta-box">
            <div class="meta-label">{{ t.invoice_date }}</div>
            <div class="meta-value">{{ invoice.invoice_date.strftime('%d.%m.%Y') }}</div>
        </div>
        <div class="meta-box">
            <div class="meta-label">{{ t.due_date }}</div>
            <div class="meta-value due-date">{% if invoice.due_date %}{{ invoice.due_date.strftime('%d.%m.%Y') }}{% else %}-{% endif %}</div>
        </div>
        <div class="meta-box">
            <div class="meta-label">{{ t.invoice_number }}</div>
            <div class="meta-value">{{ invoice.invoice_number }}</div>
        </div>
        <div class="meta-box">
            <div class="meta-label">{{ t.period }}</div>
            <div class="meta-value">{{ period_name }}</div>
        </div>
    </div>
    
    {% if entries_by_day %}
    <div class="section-title">{{ t.services }}</div>
    <table>
        <thead>
            <tr>
                <th>{{ t.description }}</th>
                <th>{{ t.date }}</th>
                <th class="center">{{ t.quantity }}</th>
                <th class="center">{{ t.rate }}</th>
                <th>{{ t.amount }}</th>
            </tr>
        </thead>
        <tbody>
            {% for day in entries_by_day %}
            {% for entry in day.entries %}
            <tr>
                <td>{{ entry.description }}</td>
                <td>{{ day.date.strftime('%d.%m.') }}</td>
                <td class="center">{{ entry.duration|fi_number }} {{ t.hours }}</td>
                <td class="center">{{ hourly_rate|fi_currency }}</td>
                <td>{{ (entry.duration * hourly_rate)|fi_currency }}</td>
            </tr>
            {% endfor %}
            {% endfor %}
        </tbody>
    </table>
    {% endif %}
    
    {% if fixed_items %}
    <div class="section-title">{{ t.other_items }}</div>
    <table>
        <thead>
            <tr>
                <th>{{ t.description }}</th>
                <th>{{ t.amount }}</th>
            </tr>
        </thead>
        <tbody>
            {% for item in fixed_items %}
            <tr>
                <td>{{ item.description }}</td>
                <td>{{ item.amount|fi_currency }}</td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
    {% endif %}
    
    <div class="totals">
        <div class="totals-box">
            {% if total_hours > 0 %}
            <div class="total-row subtotal">
                <span>{{ t.services_total }} ({{ total_hours|fi_number }} {{ t.hours }} × {{ hourly_rate|fi_currency }})</span>
                <span>{{ work_total|fi_currency }}</span>
            </div>
            {% endif %}
            {% if fixed_total > 0 %}
            <div class="total-row subtotal">
                <span>{{ t.other_items }}</span>
                <span>{{ fixed_total|fi_currency }}</span>
            </div>
            {% endif %}
            {% if user.vat_liable %}
            <div class="total-row subtotal">
                <span>{{ t.subtotal }}</span>
                <span>{{ subtotal|fi_currency }}</span>
            </div>
            <div class="total-row vat">
                <span>{{ t.vat }} {{ user.vat_percentage|fi_number }}%</span>
                <span>{{ vat_amount|fi_currency }}</span>
            </div>
            <div class="total-row grand-total">
                <span>{{ t.total }}</span>
                <span>{{ grand_total|fi_currency }}</span>
            </div>
            {% else %}
            <div class="total-row grand-total">
                <span>{{ t.total }}</span>
                <span>{{ subtotal|fi_currency }}</span>
            </div>
            <div class="total-row subtotal" style="font-size: 8px;">
                <span>{{ t.not_vat_liable }}</span>
            </div>
            {% endif %}
        </div>
    </div>
    
    {% if user.bank_account %}
    <div class="payment-info">
        <div class="payment-title">{{ t.payment_info }}</div>
        <div class="payment-details">
            <strong>{{ t.iban }}:</strong> {{ user.bank_account }}<br>
            <strong>{{ t.reference }}:</strong> {{ invoice.invoice_number }}
        </div>
    </div>
    {% endif %}
    
    {% if invoice.notes %}
    <div class="notes">
        <div class="notes-title">{{ t.notes }}</div>
        <div class="notes-content">{{ invoice.notes }}</div>
    </div>
    {% endif %}
    
    <div class="footer">
        {{ t.generated }} {{ now.strftime('%d.%m.%Y') }} klo {{ now.strftime('%H:%M') }}
    </div>
</body>
</html>
"""


def generate_invoice_pdf(invoice: Invoice, user: User) -> bytes:
    """Generate a PDF from an invoice"""
    from datetime import datetime
    
    language = invoice.language or 'fi'  # Default to Finnish
    
    # Build translations object
    t = {}
    for key in TRANSLATIONS['fi'].keys():
        t[key] = get_text(key, language)
    
    # Create a simple object to hold translations
    class TranslationDict(dict):
        def __getattr__(self, key):
            return self.get(key, key)
    
    t_obj = TranslationDict(t)
    
    # Get period name
    period_name = get_month_name(invoice.period_month, language)
    
    # Group time entries by day
    entries_by_date = {}
    for entry in invoice.time_entries:
        d = entry.entry_date
        if d not in entries_by_date:
            entries_by_date[d] = []
        entries_by_date[d].append(entry)
    
    # Build daily data
    entries_by_day = []
    total_hours = 0.0
    
    for d in sorted(entries_by_date.keys()):
        day_entries = entries_by_date[d]
        day_total = sum(e.duration for e in day_entries)
        total_hours += day_total
        
        entries_by_day.append({
            'date': d,
            'day_name': get_day_name(d, language),
            'entries': day_entries,
            'total': day_total
        })
    
    # Calculate totals
    hourly_rate = user.hourly_rate or 0.0
    work_total = total_hours * hourly_rate
    fixed_total = sum(item.amount for item in invoice.items)
    subtotal = work_total + fixed_total
    
    vat_percentage = user.vat_percentage or 25.5
    vat_amount = subtotal * vat_percentage / 100 if user.vat_liable else 0
    grand_total = subtotal + vat_amount
    
    from jinja2 import Environment
    
    # Create Jinja environment with custom filters
    env = Environment()
    
    # Finnish number formatting filters
    def fi_currency(value):
        """Format as Finnish currency: 1 234,56 €"""
        return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " €"
    
    def fi_number(value, decimals=1):
        """Format number with Finnish decimal separator"""
        return f"{value:.{decimals}f}".replace(".", ",")
    
    env.filters['fi_currency'] = fi_currency
    env.filters['fi_number'] = fi_number
    
    template = env.from_string(INVOICE_TEMPLATE)
    html_content = template.render(
        invoice=invoice,
        user=user,
        t=t_obj,
        period_name=period_name,
        entries_by_day=entries_by_day,
        fixed_items=invoice.items,
        total_hours=total_hours,
        hourly_rate=hourly_rate,
        work_total=work_total,
        fixed_total=fixed_total,
        subtotal=subtotal,
        vat_amount=vat_amount,
        grand_total=grand_total,
        now=datetime.utcnow()
    )
    
    html = HTML(string=html_content)
    pdf_bytes = html.write_pdf()
    
    return pdf_bytes
