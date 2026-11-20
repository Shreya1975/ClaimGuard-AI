import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Car, 
  Home, 
  UploadCloud, 
  FileText, 
  CheckCircle2, 
  Trash2, 
  AlertCircle,
  Sparkles
} from 'lucide-react';
import { claimsService, documentsService } from '../services/api';

const PRESET_SCENARIOS = [
  {
    label: "Motor: M01 - Valid Complete Claim",
    category: "motor",
    customer_name: "Rajesh Kumar",
    policy_number: "POL-MOT-2026-9011",
    claim_amount: 43500,
    incident_date: "2026-10-12",
    incident_description: "Vehicle collision on Western Express Highway while turning left.",
    details: { vehicle_registration: "MH02CB4510", vehicle_model: "Maruti Suzuki Swift" }
  },
  {
    label: "Motor: M02 - Date Mismatch (Claim vs Invoice)",
    category: "motor",
    customer_name: "Amit Shah",
    policy_number: "POL-MOT-2026-9012",
    claim_amount: 35000,
    incident_date: "2026-10-15",
    incident_description: "Rear fender dented during parking maneuver.",
    details: { vehicle_registration: "DL01AB9876", vehicle_model: "Hyundai Creta" }
  },
  {
    label: "Motor: M04 - Duplicate Invoice Re-use",
    category: "motor",
    customer_name: "Sanjay Patel",
    policy_number: "POL-MOT-2026-9014",
    claim_amount: 52000,
    incident_date: "2026-08-20",
    incident_description: "Engine bay underbody scraping against road median.",
    details: { vehicle_registration: "GJ01XY3344", vehicle_model: "Honda City" }
  },
  {
    label: "Property: P01 - Valid Fire Damage",
    category: "property",
    customer_name: "Dr. Sunita Deshmukh",
    policy_number: "POL-PRP-2026-4401",
    claim_amount: 360000,
    incident_date: "2026-09-02",
    incident_description: "Kitchen electrical short circuit resulting in localized fire and heavy smoke damage to cabinetry.",
    details: { property_address: "Flat 402, Sea Green Heights, Worli, Mumbai 400018", property_type: "Residential Apartment" }
  },
  {
    label: "Property: P02 - Flood Exclusion Scenario",
    category: "property",
    customer_name: "Rohan Mehra",
    policy_number: "POL-PRP-2026-4402",
    claim_amount: 610000,
    incident_date: "2026-08-15",
    incident_description: "Heavy seasonal monsoon rains caused severe river overflow and flood water inundation into basement and ground floor.",
    details: { property_address: "Villa 12, Riverview Enclave, Aluva, Kochi 683101", property_type: "Residential Villa" }
  }
];

export const SubmitClaim: React.FC = () => {
  const navigate = useNavigate();
  const [category, setCategory] = useState<'motor' | 'property'>('motor');
  const [customerName, setCustomerName] = useState('');
  const [policyNumber, setPolicyNumber] = useState('');
  const [claimAmount, setClaimAmount] = useState<number | ''>('');
  const [incidentDate, setIncidentDate] = useState('');
  const [incidentDescription, setIncidentDescription] = useState('');

  // Domain details
  const [vehicleReg, setVehicleReg] = useState('');
  const [vehicleModel, setVehicleModel] = useState('');
  const [propertyAddress, setPropertyAddress] = useState('');
  const [propertyType, setPropertyType] = useState('Residential');

  // Documents
  const [selectedFiles, setSelectedFiles] = useState<{ file: File; type: string }[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadPreset = (preset: typeof PRESET_SCENARIOS[0]) => {
    setCategory(preset.category as 'motor' | 'property');
    setCustomerName(preset.customer_name);
    setPolicyNumber(preset.policy_number);
    setClaimAmount(preset.claim_amount);
    setIncidentDate(preset.incident_date);
    setIncidentDescription(preset.incident_description);
    if (preset.category === 'motor') {
      setVehicleReg(preset.details.vehicle_registration || '');
      setVehicleModel(preset.details.vehicle_model || '');
    } else {
      setPropertyAddress(preset.details.property_address || '');
      setPropertyType(preset.details.property_type || 'Residential');
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const filesArray = Array.from(e.target.files);
      const newItems = filesArray.map(f => {
        let defaultType = 'other';
        const fn = f.name.toLowerCase();
        if (fn.includes('policy')) defaultType = 'policy';
        else if (fn.includes('form') || fn.includes('claim')) defaultType = 'claim_form';
        else if (fn.includes('rc') || fn.includes('registration')) defaultType = 'rc';
        else if (fn.includes('fir') || fn.includes('police')) defaultType = 'fir';
        else if (fn.includes('estimate') || fn.includes('quote')) defaultType = 'repair_estimate';
        else if (fn.includes('invoice') || fn.includes('bill')) defaultType = 'repair_invoice';
        else if (fn.includes('ownership') || fn.includes('deed')) defaultType = 'ownership_proof';
        else if (fn.includes('incident') || fn.includes('report')) defaultType = 'incident_report';
        return { file: f, type: defaultType };
      });
      setSelectedFiles(prev => [...prev, ...newItems]);
    }
  };

  const removeFile = (index: number) => {
    setSelectedFiles(prev => prev.filter((_, i) => i !== index));
  };

  const updateFileType = (index: number, newType: string) => {
    setSelectedFiles(prev => prev.map((item, i) => i === index ? { ...item, type: newType } : item));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      const details = category === 'motor' 
        ? { vehicle_registration: vehicleReg, vehicle_model: vehicleModel }
        : { property_address: propertyAddress, property_type: propertyType };

      // 1. Create claim
      const claim = await claimsService.create({
        customer_name: customerName,
        policy_number: policyNumber,
        category,
        claim_amount: Number(claimAmount),
        incident_date: incidentDate,
        incident_description: incidentDescription,
        details
      });

      // 2. Upload documents if attached
      if (selectedFiles.length > 0) {
        for (const item of selectedFiles) {
          await documentsService.upload(claim.id, [item.file], item.type);
        }
      }

      navigate(`/claims/${claim.id}/investigation`);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to submit claim. Please verify fields.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Submit New Insurance Claim</h1>
          <p className="text-xs text-slate-500">Ingest claim form details and supporting documents for multi-agent investigation.</p>
        </div>

        {/* Quick Demo Pre-fill Menu */}
        <div className="relative">
          <select 
            onChange={(e) => {
              const selected = PRESET_SCENARIOS.find(p => p.label === e.target.value);
              if (selected) loadPreset(selected);
            }}
            defaultValue=""
            className="text-xs font-semibold bg-brand-50 border border-brand-200 text-brand-700 px-3 py-2 rounded-lg cursor-pointer hover:bg-brand-100 transition-colors"
          >
            <option value="" disabled>⚡ Load Demo Scenario Template...</option>
            {PRESET_SCENARIOS.map(s => (
              <option key={s.label} value={s.label}>{s.label}</option>
            ))}
          </select>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
          <AlertCircle className="w-4 h-4 text-rose-500 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-6">
        {/* Insurance Category Toggle Cards */}
        <div className="grid grid-cols-2 gap-4">
          <button
            type="button"
            onClick={() => setCategory('motor')}
            className={`p-4 rounded-xl border text-left flex items-start gap-4 transition-all ${
              category === 'motor'
                ? 'bg-blue-50/70 border-brand-500 ring-2 ring-brand-500/20'
                : 'bg-white border-slate-200 hover:border-slate-300'
            }`}
          >
            <div className={`p-2.5 rounded-lg ${category === 'motor' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
              <Car className="w-6 h-6" />
            </div>
            <div>
              <div className="font-semibold text-sm text-slate-900">Motor Insurance Claim</div>
              <p className="text-xs text-slate-500 mt-0.5">Accidents, collision damage, RC & FIR reconciliation</p>
            </div>
          </button>

          <button
            type="button"
            onClick={() => setCategory('property')}
            className={`p-4 rounded-xl border text-left flex items-start gap-4 transition-all ${
              category === 'property'
                ? 'bg-indigo-50/70 border-indigo-500 ring-2 ring-indigo-500/20'
                : 'bg-white border-slate-200 hover:border-slate-300'
            }`}
          >
            <div className={`p-2.5 rounded-lg ${category === 'property' ? 'bg-indigo-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
              <Home className="w-6 h-6" />
            </div>
            <div>
              <div className="font-semibold text-sm text-slate-900">Property Insurance Claim</div>
              <p className="text-xs text-slate-500 mt-0.5">Fire, storm, flood, title deeds & contractor billing</p>
            </div>
          </button>
        </div>

        {/* Claim Particulars Card */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <h2 className="text-sm font-semibold text-slate-900 uppercase tracking-wider">
            1. Core Claim Particulars
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Customer / Policyholder Name *</label>
              <input
                type="text"
                required
                value={customerName}
                onChange={(e) => setCustomerName(e.target.value)}
                placeholder="e.g. Rajesh Kumar"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Policy Number *</label>
              <input
                type="text"
                required
                value={policyNumber}
                onChange={(e) => setPolicyNumber(e.target.value)}
                placeholder="e.g. POL-MOT-2026-9011"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Claim Amount (INR) *</label>
              <input
                type="number"
                step="any"
                required
                value={claimAmount}
                onChange={(e) => setClaimAmount(e.target.value ? parseFloat(e.target.value) : '')}
                placeholder="e.g. 43500"
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Incident Date *</label>
              <input
                type="date"
                required
                value={incidentDate}
                onChange={(e) => setIncidentDate(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Reported Incident Description *</label>
            <textarea
              required
              rows={3}
              value={incidentDescription}
              onChange={(e) => setIncidentDescription(e.target.value)}
              placeholder="Detailed description of the loss or accident..."
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
            />
          </div>
        </div>

        {/* Domain-Specific Details Card */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <h2 className="text-sm font-semibold text-slate-900 uppercase tracking-wider">
            2. {category === 'motor' ? 'Vehicle Specifics' : 'Property Specifics'}
          </h2>

          {category === 'motor' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Vehicle Registration Number *</label>
                <input
                  type="text"
                  required
                  value={vehicleReg}
                  onChange={(e) => setVehicleReg(e.target.value)}
                  placeholder="e.g. MH02CB4510"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Vehicle Model / Class</label>
                <input
                  type="text"
                  value={vehicleModel}
                  onChange={(e) => setVehicleModel(e.target.value)}
                  placeholder="e.g. Maruti Suzuki Swift"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="sm:col-span-2">
                <label className="block text-xs font-medium text-slate-700 mb-1">Property Site Address *</label>
                <input
                  type="text"
                  required
                  value={propertyAddress}
                  onChange={(e) => setPropertyAddress(e.target.value)}
                  placeholder="e.g. Flat 402, Sea Green Heights, Worli, Mumbai 400018"
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Property Type</label>
                <select
                  value={propertyType}
                  onChange={(e) => setPropertyType(e.target.value)}
                  className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-1 focus:ring-brand-500"
                >
                  <option value="Residential Apartment">Residential Apartment</option>
                  <option value="Residential Villa">Residential Villa / Independent House</option>
                  <option value="Commercial Office / Retail">Commercial Office / Retail</option>
                  <option value="Industrial Warehouse">Industrial Warehouse</option>
                </select>
              </div>
            </div>
          )}
        </div>

        {/* Supporting Documents Upload Card */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900 uppercase tracking-wider">
              3. Upload Supporting Documents
            </h2>
            <span className="text-xs text-slate-500">PDF, PNG, JPG accepted (Max 25MB)</span>
          </div>

          <label className="border-2 border-dashed border-slate-300 hover:border-brand-500 rounded-xl p-8 flex flex-col items-center justify-center cursor-pointer transition-colors bg-slate-50/50">
            <UploadCloud className="w-10 h-10 text-brand-600 mb-2" />
            <span className="text-sm font-semibold text-slate-800">Click or Drag files to attach</span>
            <span className="text-xs text-slate-500 mt-1">Upload Policy, Claim Form, RC, Estimate, Invoices, Incident Reports</span>
            <input
              type="file"
              multiple
              onChange={handleFileChange}
              className="hidden"
            />
          </label>

          {/* Uploaded Files Table */}
          {selectedFiles.length > 0 && (
            <div className="space-y-2 mt-4">
              <p className="text-xs font-semibold text-slate-600">Attached Files ({selectedFiles.length})</p>
              <div className="divide-y divide-slate-100 border border-slate-200 rounded-lg overflow-hidden">
                {selectedFiles.map((item, idx) => (
                  <div key={idx} className="p-3 bg-white flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3 truncate">
                      <FileText className="w-4 h-4 text-brand-600 shrink-0" />
                      <span className="text-xs font-medium text-slate-800 truncate">{item.file.name}</span>
                      <span className="text-[10px] text-slate-400 font-mono">({(item.file.size / 1024).toFixed(0)} KB)</span>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <select
                        value={item.type}
                        onChange={(e) => updateFileType(idx, e.target.value)}
                        className="text-xs py-1 px-2 border border-slate-200 rounded-md bg-slate-50 text-slate-700"
                      >
                        <option value="policy">Policy Schedule</option>
                        <option value="claim_form">Claim Form</option>
                        {category === 'motor' ? (
                          <>
                            <option value="rc">Registration Certificate (RC)</option>
                            <option value="fir">FIR / Police Report</option>
                          </>
                        ) : (
                          <>
                            <option value="ownership_proof">Title Deed / Lease</option>
                            <option value="incident_report">Surveyor / Fire Report</option>
                          </>
                        )}
                        <option value="repair_estimate">Repair Estimate</option>
                        <option value="repair_invoice">Repair Invoice</option>
                        <option value="photo">Damage Photo</option>
                        <option value="other">Other Document</option>
                      </select>

                      <button
                        type="button"
                        onClick={() => removeFile(idx)}
                        className="p-1 rounded text-slate-400 hover:text-rose-500"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Submit Button */}
        <div className="flex justify-end gap-3 pt-2">
          <button
            type="button"
            onClick={() => navigate('/claims')}
            className="px-5 py-2.5 text-xs font-medium text-slate-600 bg-white border border-slate-300 rounded-lg hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="flex items-center gap-2 px-6 py-2.5 text-xs font-medium text-white bg-brand-600 hover:bg-brand-500 rounded-lg shadow-sm shadow-brand-900/20 disabled:opacity-60"
          >
            {submitting ? 'Ingesting Claim & Starting Pipeline...' : 'Ingest Claim & Launch Multi-Agent AI →'}
          </button>
        </div>
      </form>
    </div>
  );
};
