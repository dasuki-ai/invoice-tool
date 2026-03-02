import { useState, useEffect, useRef } from 'react';
import { format, startOfMonth, endOfMonth, eachDayOfInterval, isToday, parseISO } from 'date-fns';
import { fi } from 'date-fns/locale';
import { entriesAPI, invoicesAPI } from '../api/client';
import { useAuth } from '../context/AuthContext';

const WEEKDAYS_FI = ['Ma', 'Ti', 'Ke', 'To', 'Pe', 'La', 'Su'];
const MONTHS_FI = ['Tammikuu', 'Helmikuu', 'Maaliskuu', 'Huhtikuu', 'Toukokuu', 'Kesäkuu', 
                   'Heinäkuu', 'Elokuu', 'Syyskuu', 'Lokakuu', 'Marraskuu', 'Joulukuu'];

// Finnish number formatting (comma as decimal separator)
const formatCurrency = (amount) => {
  return amount.toFixed(2).replace('.', ',') + ' €';
};

const formatHours = (hours) => {
  return hours.toFixed(1).replace('.', ',') + ' h';
};

// Parse Finnish date input - supports "28", "28.1", "28.1.2026"
const parseFinnishDate = (input, currentMonth, currentYear) => {
  if (!input) return null;
  
  const parts = input.split('.').map(p => parseInt(p, 10));
  
  if (parts.some(isNaN)) return null;
  
  let day, month, year;
  
  if (parts.length === 1) {
    // Just day: "28" -> use current month/year
    day = parts[0];
    month = currentMonth;
    year = currentYear;
  } else if (parts.length === 2) {
    // Day and month: "28.1" -> use current year
    day = parts[0];
    month = parts[1];
    year = currentYear;
  } else if (parts.length >= 3) {
    // Full date: "28.1.2026"
    day = parts[0];
    month = parts[1];
    year = parts[2];
    // Handle 2-digit year
    if (year < 100) year += 2000;
  }
  
  // Validate
  if (day < 1 || day > 31 || month < 1 || month > 12) return null;
  
  // Create date and validate it's real
  const date = new Date(year, month - 1, day);
  if (date.getDate() !== day || date.getMonth() !== month - 1) return null;
  
  return format(date, 'yyyy-MM-dd');
};

// Format date for display in Finnish format (d.M.)
const formatDateFi = (dateStr) => {
  if (!dateStr) return '';
  const d = parseISO(dateStr);
  const today = new Date();
  
  // If same year, show just d.M.
  if (d.getFullYear() === today.getFullYear()) {
    return `${d.getDate()}.${d.getMonth() + 1}.`;
  }
  return `${d.getDate()}.${d.getMonth() + 1}.${d.getFullYear()}`;
};

function QuickEntry({ onAdd, defaultDate }) {
  const [startTime, setStartTime] = useState('');
  const [endTime, setEndTime] = useState('');
  const [description, setDescription] = useState('');
  const [entryDate, setEntryDate] = useState(format(defaultDate || new Date(), 'yyyy-MM-dd'));
  const [dateInput, setDateInput] = useState('');
  const [loading, setLoading] = useState(false);
  const startRef = useRef(null);

  useEffect(() => {
    const newDate = format(defaultDate || new Date(), 'yyyy-MM-dd');
    setEntryDate(newDate);
    setDateInput(formatDateFi(newDate));
  }, [defaultDate]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!startTime || !endTime || !description.trim()) return;

    setLoading(true);
    try {
      await onAdd({
        start_time: startTime,
        end_time: endTime,
        description: description.trim(),
        entry_date: entryDate,
      });
      setStartTime('');
      setEndTime('');
      setDescription('');
      startRef.current?.focus();
    } catch (error) {
      console.error('Failed to add entry:', error);
    } finally {
      setLoading(false);
    }
  };

  // Handle time input - auto-format as user types
  const handleTimeInput = (value, setter) => {
    // Remove non-digits
    let digits = value.replace(/\D/g, '');
    
    // Limit to 4 digits
    digits = digits.slice(0, 4);
    
    // Format with colon
    if (digits.length >= 3) {
      setter(digits.slice(0, 2) + ':' + digits.slice(2));
    } else if (digits.length >= 1) {
      setter(digits);
    } else {
      setter('');
    }
  };

  // Handle date input change
  const handleDateInputChange = (value) => {
    setDateInput(value);
    
    // Try to parse as Finnish date
    const today = new Date();
    const parsed = parseFinnishDate(value, today.getMonth() + 1, today.getFullYear());
    if (parsed) {
      setEntryDate(parsed);
    }
  };

  // On blur, format the date nicely
  const handleDateBlur = () => {
    if (entryDate) {
      setDateInput(formatDateFi(entryDate));
    }
  };

  return (
    <form onSubmit={handleSubmit} className="bg-ink-900 border border-ink-800 rounded-xl p-4">
      <div className="flex gap-3 items-end flex-wrap">
        <div className="w-20">
          <label className="block text-xs text-ink-500 mb-1">Alku</label>
          <input
            ref={startRef}
            type="text"
            inputMode="numeric"
            value={startTime}
            onChange={(e) => handleTimeInput(e.target.value, setStartTime)}
            className="input text-sm text-center font-mono"
            placeholder="09:00"
            pattern="[0-2][0-9]:[0-5][0-9]"
            maxLength={5}
            required
          />
        </div>
        <div className="w-20">
          <label className="block text-xs text-ink-500 mb-1">Loppu</label>
          <input
            type="text"
            inputMode="numeric"
            value={endTime}
            onChange={(e) => handleTimeInput(e.target.value, setEndTime)}
            className="input text-sm text-center font-mono"
            placeholder="17:00"
            pattern="[0-2][0-9]:[0-5][0-9]"
            maxLength={5}
            required
          />
        </div>
        <div className="flex-1 min-w-[200px]">
          <label className="block text-xs text-ink-500 mb-1">Kuvaus</label>
          <input
            type="text"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="input text-sm"
            placeholder="Mitä teit?"
            required
          />
        </div>
        <div className="w-24">
          <label className="block text-xs text-ink-500 mb-1">Päivä</label>
          <input
            type="text"
            inputMode="numeric"
            value={dateInput}
            onChange={(e) => handleDateInputChange(e.target.value)}
            onBlur={handleDateBlur}
            className="input text-sm text-center font-mono"
            placeholder="28."
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="btn btn-primary h-10"
        >
          {loading ? (
            <div className="animate-spin rounded-full h-4 w-4 border-t-2 border-b-2 border-white"></div>
          ) : (
            <>
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              Lisää
            </>
          )}
        </button>
      </div>
    </form>
  );
}

function DayCard({ day, entries, onDeleteEntry, hourlyRate }) {
  const dayTotal = entries.reduce((sum, e) => sum + e.duration, 0);
  const dayAmount = dayTotal * hourlyRate;
  const dayName = WEEKDAYS_FI[day.getDay() === 0 ? 6 : day.getDay() - 1];
  const isCurrentDay = isToday(day);

  return (
    <div className={`bg-ink-900 border rounded-lg overflow-hidden ${
      isCurrentDay ? 'border-accent-500/50' : 'border-ink-800'
    }`}>
      <div className={`px-4 py-2 flex items-center justify-between ${
        isCurrentDay ? 'bg-accent-500/10' : 'bg-ink-800/50'
      }`}>
        <div className="flex items-center gap-2">
          <span className={`font-medium ${isCurrentDay ? 'text-accent-400' : 'text-ink-300'}`}>
            {dayName}
          </span>
          <span className="text-ink-500 text-sm">
            {format(day, 'd.M.yyyy')}
          </span>
          {isCurrentDay && (
            <span className="text-xs bg-accent-500/20 text-accent-400 px-2 py-0.5 rounded-full">
              Tänään
            </span>
          )}
        </div>
        <div className="text-right">
          <span className="font-mono text-sm text-ink-300">{formatHours(dayTotal)}</span>
          {hourlyRate > 0 && (
            <span className="text-ink-500 text-xs ml-2">{formatCurrency(dayAmount)}</span>
          )}
        </div>
      </div>
      
      {entries.length > 0 ? (
        <div className="divide-y divide-ink-800">
          {entries.map((entry) => (
            <div key={entry.id} className="px-4 py-2 flex items-center justify-between group">
              <div className="flex items-center gap-3">
                <span className="text-ink-500 text-xs font-mono w-20">
                  {entry.start_time && entry.end_time 
                    ? `${entry.start_time}–${entry.end_time}`
                    : formatHours(entry.duration)
                  }
                </span>
                <span className="text-ink-200 text-sm">{entry.description}</span>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-ink-400 text-xs">{formatHours(entry.duration)}</span>
                {!entry.invoice_id && (
                  <button
                    onClick={() => onDeleteEntry(entry.id)}
                    className="opacity-0 group-hover:opacity-100 text-ink-500 hover:text-red-400 transition-all"
                  >
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="px-4 py-3 text-ink-600 text-sm">Ei merkintöjä</div>
      )}
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const [currentMonth, setCurrentMonth] = useState(format(new Date(), 'yyyy-MM'));
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(new Date());

  useEffect(() => {
    loadMonth();
  }, [currentMonth]);

  const loadMonth = async () => {
    setLoading(true);
    try {
      const data = await entriesAPI.getMonthSummary(currentMonth);
      setSummary(data);
    } catch (error) {
      console.error('Failed to load month:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleAddEntry = async (entryData) => {
    await entriesAPI.quickAdd(entryData);
    loadMonth();
  };

  const handleDeleteEntry = async (entryId) => {
    if (!confirm('Poista merkintä?')) return;
    await entriesAPI.delete(entryId);
    loadMonth();
  };

  const handleCreateInvoice = async () => {
    try {
      const invoice = await invoicesAPI.create({
        period_month: currentMonth,
        language: 'fi',
        invoice_date: format(new Date(), 'yyyy-MM-dd'),
      });
      loadMonth();
      alert(`Lasku ${invoice.invoice_number} luotu!`);
    } catch (error) {
      alert(error.response?.data?.detail || 'Laskun luonti epäonnistui');
    }
  };

  const navigateMonth = (delta) => {
    const [year, month] = currentMonth.split('-').map(Number);
    const newDate = new Date(year, month - 1 + delta, 1);
    setCurrentMonth(format(newDate, 'yyyy-MM'));
  };

  // Get all days of the month
  const monthStart = startOfMonth(parseISO(`${currentMonth}-01`));
  const monthEnd = endOfMonth(monthStart);
  const daysInMonth = eachDayOfInterval({ start: monthStart, end: monthEnd });

  // Group entries by date
  const entriesByDate = {};
  if (summary?.entries_by_day) {
    summary.entries_by_day.forEach((day) => {
      entriesByDate[day.date] = day.entries;
    });
  }

  const hourlyRate = user?.hourly_rate || 0;
  
  // Get Finnish month name
  const [year, monthNum] = currentMonth.split('-').map(Number);
  const monthName = `${MONTHS_FI[monthNum - 1]} ${year}`;

  return (
    <div>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-4">
          <button
            onClick={() => navigateMonth(-1)}
            className="btn btn-ghost p-2"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <h1 className="font-display font-bold text-xl text-ink-100">
            {monthName}
          </h1>
          <button
            onClick={() => navigateMonth(1)}
            className="btn btn-ghost p-2"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
            </svg>
          </button>
          <button
            onClick={() => setCurrentMonth(format(new Date(), 'yyyy-MM'))}
            className="text-xs text-ink-500 hover:text-ink-300"
          >
            Tänään
          </button>
        </div>
        
        {summary && !summary.has_draft_invoice && (
          <button
            onClick={handleCreateInvoice}
            className="btn btn-secondary"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Luo lasku
          </button>
        )}
      </div>

      {/* Quick Entry */}
      <div className="mb-6">
        <QuickEntry onAdd={handleAddEntry} defaultDate={selectedDate} />
      </div>

      {/* Stats */}
      {summary && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
          <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
            <div className="text-ink-500 text-xs mb-1">Tunteja</div>
            <div className="font-display font-bold text-2xl text-ink-100">
              {formatHours(summary.total_hours)}
            </div>
          </div>
          <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
            <div className="text-ink-500 text-xs mb-1">Palvelut</div>
            <div className="font-display font-bold text-2xl text-accent-400">
              {formatCurrency(summary.total_amount)}
            </div>
          </div>
          <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
            <div className="text-ink-500 text-xs mb-1">Muut</div>
            <div className="font-display font-bold text-2xl text-ink-100">
              {formatCurrency(summary.fixed_items_total)}
            </div>
          </div>
          <div className="bg-ink-900 border border-ink-800 rounded-lg p-4">
            <div className="text-ink-500 text-xs mb-1">Laskutettava</div>
            <div className="font-display font-bold text-2xl text-accent-400">
              {formatCurrency(summary.grand_total)}
            </div>
          </div>
        </div>
      )}

      {/* Days */}
      {loading ? (
        <div className="flex items-center justify-center py-12">
          <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-accent-500"></div>
        </div>
      ) : (
        <div className="space-y-3">
          {daysInMonth.map((day) => {
            const dateStr = format(day, 'yyyy-MM-dd');
            const dayEntries = entriesByDate[dateStr] || [];
            
            // Only show days with entries or today
            if (dayEntries.length === 0 && !isToday(day)) return null;
            
            return (
              <DayCard
                key={dateStr}
                day={day}
                entries={dayEntries}
                onDeleteEntry={handleDeleteEntry}
                hourlyRate={hourlyRate}
              />
            );
          })}
          
          {summary?.days_with_entries === 0 && (
            <div className="text-center py-12 text-ink-500">
              <svg className="w-12 h-12 mx-auto mb-4 opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <p>Ei merkintöjä tässä kuussa</p>
              <p className="text-sm mt-1">Lisää ensimmäinen merkintä yllä</p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
