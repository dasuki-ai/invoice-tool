import { useState, useEffect } from 'react';
import { authAPI } from '../api/client';
import { useAuth } from '../context/AuthContext';

// Finnish number formatting
const formatCurrency = (amount) => {
  return amount.toFixed(2).replace('.', ',') + ' €';
};

export default function Settings() {
  const { user, refreshUser } = useAuth();
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  
  // Form state
  const [form, setForm] = useState({
    business_name: '',
    business_address: '',
    business_id: '',
    bank_account: '',
    vat_liable: false,
    vat_percentage: 25.5,
    client_name: '',
    client_address: '',
    client_business_id: '',
    hourly_rate: 0,
    monthly_items: [],
  });

  // New item form
  const [newItem, setNewItem] = useState({ description: '', amount: '' });

  useEffect(() => {
    if (user) {
      setForm({
        business_name: user.business_name || '',
        business_address: user.business_address || '',
        business_id: user.business_id || '',
        bank_account: user.bank_account || '',
        vat_liable: user.vat_liable || false,
        vat_percentage: user.vat_percentage || 25.5,
        client_name: user.client_name || '',
        client_address: user.client_address || '',
        client_business_id: user.client_business_id || '',
        hourly_rate: user.hourly_rate || 0,
        monthly_items: user.monthly_items || [],
      });
    }
  }, [user]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : type === 'number' ? parseFloat(value) || 0 : value,
    }));
  };

  const handleAddItem = () => {
    if (!newItem.description.trim() || !newItem.amount) return;
    setForm((prev) => ({
      ...prev,
      monthly_items: [
        ...prev.monthly_items,
        { description: newItem.description.trim(), amount: parseFloat(newItem.amount) },
      ],
    }));
    setNewItem({ description: '', amount: '' });
  };

  const handleRemoveItem = (index) => {
    setForm((prev) => ({
      ...prev,
      monthly_items: prev.monthly_items.filter((_, i) => i !== index),
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    setMessage('');
    try {
      await authAPI.updateSettings(form);
      await refreshUser();
      setMessage('Asetukset tallennettu!');
      setTimeout(() => setMessage(''), 3000);
    } catch (error) {
      setMessage('Tallennus epäonnistui');
      console.error(error);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-2xl">
      <h1 className="font-display font-bold text-xl text-ink-100 mb-6">Asetukset</h1>

      {message && (
        <div className={`mb-4 p-3 rounded-lg text-sm ${
          message.includes('epäonnistui') 
            ? 'bg-red-500/10 border border-red-500/20 text-red-400'
            : 'bg-green-500/10 border border-green-500/20 text-green-400'
        }`}>
          {message}
        </div>
      )}

      <div className="space-y-8">
        {/* Your Business */}
        <section className="bg-ink-900 border border-ink-800 rounded-xl p-6">
          <h2 className="font-medium text-ink-100 mb-4">Oma yritys</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-xs text-ink-500 mb-1">Yrityksen nimi</label>
              <input
                type="text"
                name="business_name"
                value={form.business_name}
                onChange={handleChange}
                className="input"
                placeholder="Oy Yritys Ab"
              />
            </div>
            <div>
              <label className="block text-xs text-ink-500 mb-1">Osoite</label>
              <textarea
                name="business_address"
                value={form.business_address}
                onChange={handleChange}
                className="input min-h-[80px] resize-none"
                placeholder="Katuosoite&#10;00100 Helsinki"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-xs text-ink-500 mb-1">Y-tunnus</label>
                <input
                  type="text"
                  name="business_id"
                  value={form.business_id}
                  onChange={handleChange}
                  className="input"
                  placeholder="1234567-8"
                />
              </div>
              <div>
                <label className="block text-xs text-ink-500 mb-1">Pankkitili (IBAN)</label>
                <input
                  type="text"
                  name="bank_account"
                  value={form.bank_account}
                  onChange={handleChange}
                  className="input"
                  placeholder="FI12 3456 7890 1234 56"
                />
              </div>
            </div>
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  name="vat_liable"
                  checked={form.vat_liable}
                  onChange={handleChange}
                  className="w-4 h-4 rounded border-ink-700 bg-ink-800 text-accent-500 focus:ring-accent-500"
                />
                <span className="text-sm text-ink-300">ALV-velvollinen</span>
              </label>
              {form.vat_liable && (
                <div className="flex items-center gap-2">
                  <label className="text-xs text-ink-500">ALV-%</label>
                  <input
                    type="number"
                    name="vat_percentage"
                    value={form.vat_percentage}
                    onChange={handleChange}
                    className="input w-20 text-sm"
                    step="0.1"
                  />
                </div>
              )}
            </div>
          </div>
        </section>

        {/* Client */}
        <section className="bg-ink-900 border border-ink-800 rounded-xl p-6">
          <h2 className="font-medium text-ink-100 mb-4">Asiakas</h2>
          <div className="space-y-4">
            <div>
              <label className="block text-xs text-ink-500 mb-1">Asiakkaan nimi</label>
              <input
                type="text"
                name="client_name"
                value={form.client_name}
                onChange={handleChange}
                className="input"
                placeholder="Asiakas Oy"
              />
            </div>
            <div>
              <label className="block text-xs text-ink-500 mb-1">Asiakkaan osoite</label>
              <textarea
                name="client_address"
                value={form.client_address}
                onChange={handleChange}
                className="input min-h-[80px] resize-none"
                placeholder="Katuosoite&#10;00100 Helsinki"
              />
            </div>
            <div>
              <label className="block text-xs text-ink-500 mb-1">Asiakkaan Y-tunnus</label>
              <input
                type="text"
                name="client_business_id"
                value={form.client_business_id}
                onChange={handleChange}
                className="input"
                placeholder="1234567-8"
              />
            </div>
          </div>
        </section>

        {/* Rates */}
        <section className="bg-ink-900 border border-ink-800 rounded-xl p-6">
          <h2 className="font-medium text-ink-100 mb-4">Hinnoittelu</h2>
          <div>
            <label className="block text-xs text-ink-500 mb-1">Tuntihinta (€)</label>
            <input
              type="number"
              name="hourly_rate"
              value={form.hourly_rate}
              onChange={handleChange}
              className="input w-32"
              step="0.01"
              min="0"
            />
          </div>
        </section>

        {/* Fixed Monthly Items */}
        <section className="bg-ink-900 border border-ink-800 rounded-xl p-6">
          <h2 className="font-medium text-ink-100 mb-4">Muut kuukausiveloitukset</h2>
          <p className="text-ink-500 text-sm mb-4">
            Nämä veloitukset lisätään automaattisesti jokaiselle laskulle.
          </p>
          
          {form.monthly_items.length > 0 && (
            <div className="space-y-2 mb-4">
              {form.monthly_items.map((item, index) => (
                <div key={index} className="flex items-center justify-between bg-ink-800 rounded-lg px-4 py-2">
                  <span className="text-ink-200">{item.description}</span>
                  <div className="flex items-center gap-3">
                    <span className="text-ink-400">{formatCurrency(item.amount)}</span>
                    <button
                      onClick={() => handleRemoveItem(index)}
                      className="text-ink-500 hover:text-red-400"
                    >
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
          
          <div className="flex gap-2">
            <input
              type="text"
              value={newItem.description}
              onChange={(e) => setNewItem({ ...newItem, description: e.target.value })}
              className="input flex-1"
              placeholder="Kuvaus"
            />
            <input
              type="number"
              value={newItem.amount}
              onChange={(e) => setNewItem({ ...newItem, amount: e.target.value })}
              className="input w-24"
              placeholder="Summa"
              step="0.01"
            />
            <button
              onClick={handleAddItem}
              className="btn btn-secondary"
            >
              Lisää
            </button>
          </div>
        </section>

        {/* Save Button */}
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn btn-primary w-full"
        >
          {saving ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-t-2 border-b-2 border-white"></div>
              Tallennetaan...
            </>
          ) : (
            'Tallenna asetukset'
          )}
        </button>
      </div>
    </div>
  );
}
