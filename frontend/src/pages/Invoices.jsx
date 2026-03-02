import { useState, useEffect } from 'react';
import { invoicesAPI } from '../api/client';
import { useAuth } from '../context/AuthContext';

const MONTHS_FI = ['Tammikuu', 'Helmikuu', 'Maaliskuu', 'Huhtikuu', 'Toukokuu', 'Kesäkuu', 
                   'Heinäkuu', 'Elokuu', 'Syyskuu', 'Lokakuu', 'Marraskuu', 'Joulukuu'];

// Finnish number formatting
const formatCurrency = (amount) => {
  return amount.toFixed(2).replace('.', ',') + ' €';
};

const formatDate = (dateStr) => {
  const date = new Date(dateStr);
  return `${date.getDate()}.${date.getMonth() + 1}.${date.getFullYear()}`;
};

const getMonthName = (periodMonth) => {
  const [year, month] = periodMonth.split('-').map(Number);
  return `${MONTHS_FI[month - 1]} ${year}`;
};

const STATUS_LABELS = {
  draft: 'Luonnos',
  finalized: 'Valmis'
};

function InvoiceCard({ invoice, onDownload, onDelete, onFinalize }) {
  const [showDetails, setShowDetails] = useState(false);

  return (
    <div className="bg-ink-900 border border-ink-800 rounded-xl overflow-hidden">
      <div 
        className="p-4 cursor-pointer hover:bg-ink-800/50 transition-colors"
        onClick={() => setShowDetails(!showDetails)}
      >
        <div className="flex items-center justify-between">
          <div>
            <div className="flex items-center gap-3">
              <span className="font-mono text-sm text-accent-400">{invoice.invoice_number}</span>
              <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                invoice.status === 'finalized'
                  ? 'bg-green-500/20 text-green-400'
                  : 'bg-yellow-500/20 text-yellow-400'
              }`}>
                {STATUS_LABELS[invoice.status] || invoice.status}
              </span>
            </div>
            <div className="text-ink-400 text-sm mt-1">
              {getMonthName(invoice.period_month)}
            </div>
          </div>
          <div className="text-right">
            <div className="font-display font-bold text-xl text-ink-100">
              {formatCurrency(invoice.total)}
            </div>
            <div className="text-ink-500 text-xs">
              Eräpäivä: {invoice.due_date ? formatDate(invoice.due_date) : '-'}
            </div>
          </div>
        </div>
      </div>
      
      {showDetails && (
        <div className="border-t border-ink-800 p-4 bg-ink-800/30">
          <div className="flex gap-2 justify-end">
            <button
              onClick={() => onDownload(invoice)}
              className="btn btn-secondary text-sm"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              Lataa PDF
            </button>
            <button
              onClick={() => onDelete(invoice)}
              className="btn btn-ghost text-sm text-red-400 hover:text-red-300"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              Poista
            </button>
            {invoice.status === 'draft' && (
              <>
                <button
                  onClick={() => onFinalize(invoice)}
                  className="btn btn-primary text-sm"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  Viimeistele
                </button>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default function Invoices() {
  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    loadInvoices();
  }, []);

  const loadInvoices = async () => {
    setLoading(true);
    try {
      const data = await invoicesAPI.list();
      setInvoices(data);
    } catch (error) {
      console.error('Failed to load invoices:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDownload = async (invoice) => {
    try {
      const blob = await invoicesAPI.downloadPdf(invoice.id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${invoice.invoice_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (error) {
      console.error('Failed to download PDF:', error);
    }
  };

  const handleDelete = async (invoice) => {
    const message = invoice.status === 'finalized'
      ? 'Poista valmis lasku pysyvästi? Tuntimerkinnät vapautetaan uudelleen käytettäväksi.'
      : 'Poista lasku? Tuntimerkinnät vapautetaan.';
    if (!confirm(message)) return;
    try {
      await invoicesAPI.delete(invoice.id);
      loadInvoices();
    } catch (error) {
      alert(error.response?.data?.detail || 'Laskun poisto epäonnistui');
    }
  };

  const handleFinalize = async (invoice) => {
    if (!confirm('Viimeistele lasku? Sitä ei voi enää muokata.')) return;
    try {
      await invoicesAPI.finalize(invoice.id);
      loadInvoices();
    } catch (error) {
      alert(error.response?.data?.detail || 'Laskun viimeistely epäonnistui');
    }
  };

  const filteredInvoices = invoices.filter((inv) => {
    if (filter === 'draft') return inv.status === 'draft';
    if (filter === 'finalized') return inv.status === 'finalized';
    return true;
  });

  const stats = {
    total: invoices.length,
    draft: invoices.filter((i) => i.status === 'draft').length,
    finalized: invoices.filter((i) => i.status === 'finalized').length,
    totalAmount: invoices.filter((i) => i.status === 'finalized').reduce((sum, i) => sum + i.total, 0),
  };

  const FILTER_LABELS = {
    all: 'Kaikki',
    draft: 'Luonnokset',
    finalized: 'Valmiit'
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-display font-bold text-xl text-ink-100">Laskut</h1>
        <div className="flex gap-2">
          {['all', 'draft', 'finalized'].map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                filter === f
                  ? 'bg-accent-500/20 text-accent-400'
                  : 'text-ink-400 hover:text-ink-200 hover:bg-ink-800'
              }`}
            >
              {FILTER_LABELS[f]}
            </button>
          ))}
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
          <div className="text-ink-500 text-xs mb-1">Laskuja yhteensä</div>
          <div className="font-display font-bold text-2xl text-ink-100">{stats.total}</div>
        </div>
        <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
          <div className="text-ink-500 text-xs mb-1">Luonnoksia</div>
          <div className="font-display font-bold text-2xl text-yellow-400">{stats.draft}</div>
        </div>
        <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
          <div className="text-ink-500 text-xs mb-1">Valmiita</div>
          <div className="font-display font-bold text-2xl text-green-400">{stats.finalized}</div>
        </div>
        <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
          <div className="text-ink-500 text-xs mb-1">Laskutettu yhteensä</div>
          <div className="font-display font-bold text-2xl text-accent-400">{formatCurrency(stats.totalAmount)}</div>
        </div>
      </div>

      {/* Invoice List */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-accent-500"></div>
        </div>
      ) : filteredInvoices.length === 0 ? (
        <div className="text-center py-12 text-ink-500">
          <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <p>Ei laskuja vielä</p>
          <p className="text-sm mt-1">Luo ensimmäinen lasku Etusivulta</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredInvoices.map((invoice) => (
            <InvoiceCard
              key={invoice.id}
              invoice={invoice}
              onDownload={handleDownload}
              onDelete={handleDelete}
              onFinalize={handleFinalize}
            />
          ))}
        </div>
      )}
    </div>
  );
}
