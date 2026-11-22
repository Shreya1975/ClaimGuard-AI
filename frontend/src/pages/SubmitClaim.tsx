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
  Sparkles,
  Phone,
  Mail,
  MapPin,
  Clock,
  Calendar,
  Users,
  DollarSign
} from 'lucide-react';
import { claimsService, documentsService } from '../services/api';
import { FNOLResponse } from '../types';

const PRESET_SCENARIOS = [
  {
    label: "Motor: M01 - Routine Valid Claim (Clean)",
    category: "motor" as const,
    customer_name: "Rajesh Kumar",
    contact_email: "rajesh.kumar@example.com",
    contact_phone: "+91 98201 44552",
    policy_number: "POL-MOT-2026-9011",
    estimated_damage_amount: 45000,
    claim_amount: 43500,
    incident_date: "2026-10-12",
    incident_time: "14:30",
    incident_location: "Western Express Highway, Andheri Flyover, Mumbai",
    incident_description: "Vehicle collision on Western Express Highway while turning left during moderate traffic.",
    third_party_involved: false,
    third_party_details: {},
    details: { vehicle_registration: "MH02CB4510", vehicle_model: "Maruti Suzuki Swift" }
  },
  {
    label: "Motor: M02 - Date Mismatch (Claim vs Invoice)",
    category: "motor" as const,
    customer_name: "Amit Shah",
    contact_email: "amit.shah@example.com",
    contact_phone: "+91 98112 33445",
    policy_number: "POL-MOT-2026-9012",
    estimated_damage_amount: 32000,
    claim_amount: 35000,
    incident_date: "2026-10-15",
    incident_time: "18:45",
    incident_location: "Ring Road Sector 14, New Delhi",
    incident_description: "Rear fender dented during parking maneuver against underground pillar.",
    third_party_involved: false,
    third_party_details: {},
    details: { vehicle_registration: "DL01AB9876", vehicle_model: "Hyundai Creta" }
  },
  {
    label: "Motor: M04 - Duplicate Invoice Alert",
    category: "motor" as const,
    customer_name: "Sanjay Patel",
    contact_email: "sanjay.patel@example.com",
    contact_phone: "+91 97234 55667",
    policy_number: "POL-MOT-2026-9014",
    estimated_damage_amount: 50000,
    claim_amount: 52000,
    incident_date: "2026-08-20",
    incident_time: "21:10",
    incident_location: "SG Highway, Bodakdev Junction, Ahmedabad",
    incident_description: "Engine bay underbody scraping against road median curb.",
    third_party_involved: false,
    third_party_details: {},
    details: { vehicle_registration: "GJ01XY3344", vehicle_model: "Honda City" }
  },
  {
    label: "Motor: M06 - Third-Party Commercial Collision",
    category: "motor" as const,
    customer_name: "Karan Singhania",
    contact_email: "karan.singhania@example.com",
    contact_phone: "+91 98300 11223",
    policy_number: "POL-MOT-2026-9016",
    estimated_damage_amount: 75000,
    claim_amount: 78000,
    incident_date: "2026-09-10",
    incident_time: "11:20",
    incident_location: "Park Street Crossing, Kolkata",
    incident_description: "Side-swipe collision involving commercial delivery mini-truck at intersection.",
    third_party_involved: true,
    third_party_details: { driver_name: "Ramesh Yadav", vehicle: "Tata Ace Delivery", phone: "+91 99001 22334" },
    details: { vehicle_registration: "WB02EF8899", vehicle_model: "Kia Seltos" }
  },
  {
    label: "Property: P01 - Kitchen Fire Damage (Clean)",
    category: "property" as const,
    customer_name: "Dr. Sunita Deshmukh",
    contact_email: "dr.deshmukh@example.com",
    contact_phone: "+91 98200 99887",
    policy_number: "POL-PRP-2026-4401",
    estimated_damage_amount: 350000,
    claim_amount: 360000,
    incident_date: "2026-09-02",
    incident_time: "08:15",
    incident_location: "Flat 402, Sea Green Heights, Worli, Mumbai 400018",
    incident_description: "Kitchen electrical short circuit resulting in localized fire and heavy smoke damage to modular cabinetry.",
    third_party_involved: false,
    third_party_details: {},
    details: { property_address: "Flat 402, Sea Green Heights, Worli, Mumbai 400018", property_type: "Residential Apartment" }
  },
  {
    label: "Property: P02 - Flood Exclusion Scenario",
    category: "property" as const,
    customer_name: "Rohan Mehra",
    contact_email: "rohan.mehra@example.com",
    contact_phone: "+91 94471 22334",
    policy_number: "POL-PRP-2026-4402",
    estimated_damage_amount: 600000,
    claim_amount: 610000,
    incident_date: "2026-08-15",
    incident_time: "04:00",
    incident_location: "Villa 12, Riverview Enclave, Aluva, Kochi 683101",
    incident_description: "Heavy seasonal monsoon rains caused severe river overflow and flood water inundation into basement and ground floor.",
    third_party_involved: false,
    third_party_details: {},
    details: { property_address: "Villa 12, Riverview Enclave, Aluva, Kochi 683101", property_type: "Residential Villa" }
  }
];

export const SubmitClaim: React.FC = () => {
  const navigate = useNavigate();
  const [category, setCategory] = useState<'motor' | 'property'>('motor');

  // FNOL Customer & Contact
  const [customerName, setCustomerName] = useState('');
  const [contactEmail, setContactEmail] = useState('');
  const [contactPhone, setContactPhone] = useState('');
  const [policyNumber, setPolicyNumber] = useState('');

  // Financial Exposure
  const [estimatedDamage, setEstimatedDamage] = useState<number | ''>('');
  const [claimAmount, setClaimAmount] = useState<number | ''>('');

  // Incident Telemetry
  const [incidentDate, setIncidentDate] = useState('');
  const [incidentTime, setIncidentTime] = useState('');
  const [incidentLocation, setIncidentLocation] = useState('');
  const [incidentDescription, setIncidentDescription] = useState('');

  // Third Party Liability
  const [thirdPartyInvolved, setThirdPartyInvolved] = useState(false);
  const [tpDriverName, setTpDriverName] = useState('');
  const [tpVehicleOrProp, setTpVehicleOrProp] = useState('');
  const [tpPhone, setTpPhone] = useState('');

  // Domain specifics
  const [vehicleReg, setVehicleReg] = useState('');
  const [vehicleModel, setVehicleModel] = useState('');
  const [propertyAddress, setPropertyAddress] = useState('');
  const [propertyType, setPropertyType] = useState('Residential Apartment');

  // Documents
  const [selectedFiles, setSelectedFiles] = useState<{ file: File; type: string }[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [fnolSuccess, setFnolSuccess] = useState<FNOLResponse | null>(null);
  const resetFNOLForm = () => {
    // Step 1: Policy and Contact
    setCategory('motor');
    setCustomerName('');
    setContactEmail('');
    setContactPhone('');
    setPolicyNumber('');

    // Step 2: Financial Exposure
    setEstimatedDamage('');
    setClaimAmount('');

    // Step 3: Incident Telemetry
    setIncidentDate('');
    setIncidentTime('');
    setIncidentLocation('');
    setIncidentDescription('');

    // Step 4: Third Party Liability
    setThirdPartyInvolved(false);
    setTpDriverName('');
    setTpVehicleOrProp('');
    setTpPhone('');

    // Step 5: Domain Specific Details
    setVehicleReg('');
    setVehicleModel('');
    setPropertyAddress('');
    setPropertyType('Residential Apartment');

    // Step 6: Uploaded Documents
    setSelectedFiles([]);

    // Clear previous submission status
    // Clear uploaded documents
    setSelectedFiles([]);

    // Clear form error
    setError('');
  };

  const loadPreset = (preset: typeof PRESET_SCENARIOS[0]) => {
    setCategory(preset.category);
    setCustomerName(preset.customer_name);
    setContactEmail(preset.contact_email);
    setContactPhone(preset.contact_phone);
    setPolicyNumber(preset.policy_number);
    setEstimatedDamage(preset.estimated_damage_amount);
    setClaimAmount(preset.claim_amount);
    setIncidentDate(preset.incident_date);
    setIncidentTime(preset.incident_time);
    setIncidentLocation(preset.incident_location);
    setIncidentDescription(preset.incident_description);
    setThirdPartyInvolved(preset.third_party_involved);
    if (preset.third_party_involved && preset.third_party_details) {
      setTpDriverName(preset.third_party_details.driver_name || '');
      setTpVehicleOrProp(preset.third_party_details.vehicle || '');
      setTpPhone(preset.third_party_details.phone || '');
    } else {
      setTpDriverName('');
      setTpVehicleOrProp('');
      setTpPhone('');
    }

    if (preset.category === 'motor') {
      setVehicleReg(preset.details.vehicle_registration || '');
      setVehicleModel(preset.details.vehicle_model || '');
    } else {
      setPropertyAddress(preset.details.property_address || '');
      setPropertyType(preset.details.property_type || 'Residential Apartment');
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

    // Pre-flight validation checks with meaningful messages
    const trimmedCustomer = customerName.trim();
    const trimmedPolicy = policyNumber.trim();
    const trimmedLocation = incidentLocation.trim();
    const trimmedDescription = incidentDescription.trim();
    const damageNum = Number(estimatedDamage);

    console.log('[SubmitClaim.handleSubmit] Triggered FNOL form submission.');
    console.log('[SubmitClaim.handleSubmit] Validating inputs:', {
      customer: trimmedCustomer,
      policy: trimmedPolicy,
      category,
      incidentDate,
      estimatedDamage: damageNum,
      location: trimmedLocation,
      thirdPartyInvolved,
      filesCount: selectedFiles.length
    });

    if (!trimmedCustomer) {
      console.warn('[SubmitClaim.validation] Customer Name is missing.');
      setError('Please provide the Customer / Policyholder Full Name.');
      return;
    }

    if (!trimmedPolicy) {
      console.warn('[SubmitClaim.validation] Policy Number is missing.');
      setError('Please provide the Policy Schedule Number.');
      return;
    }

    if (!incidentDate) {
      console.warn('[SubmitClaim.validation] Incident Date is missing.');
      setError('Please select a valid Incident Date.');
      return;
    }

    if (!damageNum || damageNum <= 0) {
      console.warn('[SubmitClaim.validation] Invalid Estimated Damage Amount:', estimatedDamage);
      setError('Please enter a valid Estimated Damage Amount greater than 0 INR.');
      return;
    }

    if (!trimmedLocation) {
      console.warn('[SubmitClaim.validation] Incident Location is missing.');
      setError('Please provide the Incident Location (Street / Landmark / City).');
      return;
    }

    if (!trimmedDescription) {
      console.warn('[SubmitClaim.validation] Incident Description is missing.');
      setError('Please provide a detailed description of the incident / peril.');
      return;
    }

    if (category === 'motor' && !vehicleReg.trim()) {
      console.warn('[SubmitClaim.validation] Vehicle Registration Plate missing for motor claim.');
      setError('Vehicle Registration Number (RC Plate) is mandatory for Motor Insurance claims.');
      return;
    }

    if (category === 'property' && !propertyAddress.trim()) {
      console.warn('[SubmitClaim.validation] Property Address missing for property claim.');
      setError('Property Full Physical Address is mandatory for Property Insurance claims.');
      return;
    }

    setSubmitting(true);

    try {
      const details = category === 'motor'
        ? { vehicle_registration: vehicleReg.trim().toUpperCase(), vehicle_model: vehicleModel.trim() }
        : { property_address: propertyAddress.trim(), property_type: propertyType };

      const thirdPartyDetails = thirdPartyInvolved ? {
        driver_name: tpDriverName.trim(),
        vehicle_or_property: tpVehicleOrProp.trim(),
        phone: tpPhone.trim()
      } : {};

      const fnolPayload = {
        customer_name: trimmedCustomer,
        contact_email: contactEmail.trim() || undefined,
        contact_phone: contactPhone.trim() || undefined,
        policy_number: trimmedPolicy,
        category,
        incident_date: incidentDate,
        incident_time: incidentTime.trim() || undefined,
        incident_location: trimmedLocation,
        incident_description: trimmedDescription,
        estimated_damage_amount: damageNum,
        claim_amount: Number(claimAmount) > 0 ? Number(claimAmount) : damageNum,
        third_party_involved: thirdPartyInvolved,
        third_party_details: thirdPartyDetails,
        details
      };

      console.log('[SubmitClaim.handleSubmit] Dispatching FNOL to API:', fnolPayload);

      // 1. Submit First Notice of Loss (FNOL)
      const res = await claimsService.submitFNOL(fnolPayload);
      console.log('[SubmitClaim.handleSubmit] FNOL successfully registered:', res);

      // 2. Upload documents if selected

      // 2. Upload documents if selected
      if (selectedFiles.length > 0) {
        console.log(
          `[SubmitClaim.handleSubmit] Ingesting ${selectedFiles.length} supporting document(s)...`
        );

        for (const item of selectedFiles) {
          await documentsService.upload(
            res.claim_id,
            [item.file],
            item.type
          );
        }

        console.log(
          '[SubmitClaim.handleSubmit] Document ingestion complete.'
        );

        // Reset all five FNOL sections after successful upload
        resetFNOLForm();

        // Navigate to investigation
        navigate(`/claims/${res.claim_id}/investigation`);

      } else {
        // Preserve success response
        setFnolSuccess(res);

        // Reset all five FNOL sections
        resetFNOLForm();
      }

    } catch (err: any) {
      console.error('[SubmitClaim.handleSubmit] Error during FNOL submission:', err);
      console.error('[SubmitClaim.handleSubmit] Error response:', err.response);

      let errorMsg = 'Failed to submit FNOL. Please verify required fields.';
      const detail = err.response?.data?.detail;

      if (Array.isArray(detail)) {
        // Parse and format FastAPI 422 validation error objects
        errorMsg = detail
          .map((d: any) => {
            const loc = Array.isArray(d.loc) ? d.loc.filter((l: any) => l !== 'body').join('.') : 'Field';
            return `${loc}: ${d.msg}`;
          })
          .join('; ');
      } else if (typeof detail === 'string') {
        errorMsg = detail;
      } else if (err.response?.data?.message) {
        errorMsg = err.response.data.message;
      } else if (err.message) {
        if (err.message.includes('Network Error')) {
          errorMsg = 'Network Error: Unable to communicate with ClaimGuard API server on port 8000. Please verify the backend is running.';
        } else {
          errorMsg = err.message;
        }
      }

      setError(errorMsg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">First Notice of Loss (FNOL) Intake</h1>
          <p className="text-xs text-slate-500">Capture initial incident report, liability telemetry, and supporting documents.</p>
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

      {/* Post-FNOL Success Banner */}
      {fnolSuccess && (
        <div className="p-6 rounded-xl bg-emerald-50 border border-emerald-200 text-slate-800 space-y-4">
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-emerald-600 rounded-lg text-white">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-emerald-950">FNOL Registered Successfully!</h3>
                <p className="text-xs text-emerald-800">Claim File: <span className="font-mono font-bold text-emerald-900">{fnolSuccess.claim_number}</span></p>
              </div>
            </div>
            <span className="px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 uppercase tracking-wide">
              {fnolSuccess.registration_status}
            </span>
          </div>

          <div className="bg-white p-4 rounded-lg border border-emerald-100 text-xs space-y-2">
            <p className="font-semibold text-slate-900">Mandatory Supporting Documents Required for {fnolSuccess.category.toUpperCase()}:</p>
            <div className="grid grid-cols-2 gap-2 text-slate-600">
              {fnolSuccess.required_documents.map(d => (
                <div key={d} className="flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                  <span className="capitalize">{d.replace('_', ' ')}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-3 pt-2">
            <button
              onClick={() => navigate(`/claims/${fnolSuccess.claim_id}`)}
              className="px-4 py-2 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg transition-colors shadow-sm"
            >
              Upload Documents & View Dossier →
            </button>
            <button
              onClick={() => {
                setFnolSuccess(null);
                navigate('/claims');
              }}
              className="px-4 py-2 bg-white border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-lg transition-colors"
            >
              Back to Claims Directory
            </button>
          </div>
        </div>
      )}

      {/* Main FNOL Form */}
      {!fnolSuccess && (
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Insurance Line Toggle */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <label className="text-xs font-semibold text-slate-700 uppercase tracking-wider">Select Insurance Category *</label>
            <div className="grid grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setCategory('motor')}
                className={`flex items-center gap-3 p-3.5 rounded-lg border text-left transition-all ${category === 'motor'
                  ? 'border-brand-600 bg-brand-50/60 ring-2 ring-brand-500/20'
                  : 'border-slate-200 hover:border-slate-300'
                  }`}
              >
                <div className={`p-2 rounded-lg ${category === 'motor' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
                  <Car className="w-5 h-5" />
                </div>
                <div>
                  <div className="text-sm font-bold text-slate-900">Motor Insurance</div>
                  <div className="text-[11px] text-slate-500">Collision, theft, damage, third-party</div>
                </div>
              </button>

              <button
                type="button"
                onClick={() => setCategory('property')}
                className={`flex items-center gap-3 p-3.5 rounded-lg border text-left transition-all ${category === 'property'
                  ? 'border-brand-600 bg-brand-50/60 ring-2 ring-brand-500/20'
                  : 'border-slate-200 hover:border-slate-300'
                  }`}
              >
                <div className={`p-2 rounded-lg ${category === 'property' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-600'}`}>
                  <Home className="w-5 h-5" />
                </div>
                <div>
                  <div className="text-sm font-bold text-slate-900">Property Insurance</div>
                  <div className="text-[11px] text-slate-500">Fire, flood, water ingress, structural</div>
                </div>
              </button>
            </div>
          </div>

          {/* Customer & Policy Information */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
              <Users className="w-4 h-4 text-brand-600" /> Insured Claimant & Policy Details
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Customer / Policyholder Full Name *</label>
                <input
                  type="text"
                  required
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="e.g. Rajesh Kumar"
                  className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Policy Schedule Number *</label>
                <input
                  type="text"
                  required
                  value={policyNumber}
                  onChange={(e) => setPolicyNumber(e.target.value)}
                  placeholder="e.g. POL-MOT-2026-9011"
                  className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500 font-mono"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Contact Email Address</label>
                <div className="relative">
                  <Mail className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                  <input
                    type="email"
                    value={contactEmail}
                    onChange={(e) => setContactEmail(e.target.value)}
                    placeholder="e.g. claimant@example.com"
                    className="w-full text-xs pl-8 pr-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Contact Phone Number</label>
                <div className="relative">
                  <Phone className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                  <input
                    type="tel"
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    placeholder="e.g. +91 98201 44552"
                    className="w-full text-xs pl-8 pr-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Incident Telemetry & Damage Exposure */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
              <Calendar className="w-4 h-4 text-brand-600" /> Incident Telemetry & Financial Exposure
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Incident Date *</label>
                <input
                  type="date"
                  required
                  value={incidentDate}
                  onChange={(e) => setIncidentDate(e.target.value)}
                  className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Incident Time</label>
                <div className="relative">
                  <Clock className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                  <input
                    type="time"
                    value={incidentTime}
                    onChange={(e) => setIncidentTime(e.target.value)}
                    className="w-full text-xs pl-8 pr-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Estimated Damage Amount (INR) *</label>
                <input
                  type="number"
                  required
                  min="0"
                  step="100"
                  value={estimatedDamage}
                  onChange={(e) => setEstimatedDamage(Number(e.target.value) || '')}
                  placeholder="e.g. 45000"
                  className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Incident Location (Street / Landmark / City) *</label>
              <div className="relative">
                <MapPin className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  required
                  value={incidentLocation}
                  onChange={(e) => setIncidentLocation(e.target.value)}
                  placeholder="e.g. Western Express Highway, Andheri Flyover, Mumbai"
                  className="w-full text-xs pl-8 pr-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Detailed Description of Accident / Peril *</label>
              <textarea
                required
                rows={3}
                value={incidentDescription}
                onChange={(e) => setIncidentDescription(e.target.value)}
                placeholder="Describe how the accident/damage occurred..."
                className="w-full text-xs p-3 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
          </div>

          {/* Domain Specific Fields */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
              {category === 'motor' ? <Car className="w-4 h-4 text-brand-600" /> : <Home className="w-4 h-4 text-brand-600" />}
              {category === 'motor' ? 'Vehicle Registration & Asset Specifics' : 'Property Asset & Address Specifics'}
            </h2>

            {category === 'motor' ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Vehicle Registration Number (RC Plate) *</label>
                  <input
                    type="text"
                    required
                    value={vehicleReg}
                    onChange={(e) => setVehicleReg(e.target.value.toUpperCase())}
                    placeholder="e.g. MH02CB4510"
                    className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500 font-mono"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Vehicle Make & Model</label>
                  <input
                    type="text"
                    value={vehicleModel}
                    onChange={(e) => setVehicleModel(e.target.value)}
                    placeholder="e.g. Maruti Suzuki Swift VXI"
                    className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Property Full Physical Address *</label>
                  <input
                    type="text"
                    required
                    value={propertyAddress}
                    onChange={(e) => setPropertyAddress(e.target.value)}
                    placeholder="e.g. Flat 402, Sea Green Heights, Worli, Mumbai"
                    className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Property Structure Type</label>
                  <select
                    value={propertyType}
                    onChange={(e) => setPropertyType(e.target.value)}
                    className="w-full text-xs px-3 py-2 border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
                  >
                    <option value="Residential Apartment">Residential Apartment</option>
                    <option value="Residential Villa">Residential Villa / Independent House</option>
                    <option value="Commercial Office">Commercial Office</option>
                    <option value="Industrial Warehouse">Industrial Warehouse</option>
                  </select>
                </div>
              </div>
            )}
          </div>

          {/* Third Party Liability Section */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
                  <Users className="w-4 h-4 text-brand-600" /> Third-Party Involvement & Subrogation
                </h3>
                <p className="text-[11px] text-slate-500">Check if other vehicles, pedestrians, or adjacent property owners were involved in this incident.</p>
              </div>
              <input
                type="checkbox"
                checked={thirdPartyInvolved}
                onChange={(e) => setThirdPartyInvolved(e.target.checked)}
                className="w-4 h-4 rounded text-brand-600 focus:ring-brand-500 border-slate-300 cursor-pointer"
              />
            </div>

            {thirdPartyInvolved && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 bg-slate-50 p-3 rounded-lg border border-slate-200">
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-1">Third-Party Name</label>
                  <input
                    type="text"
                    value={tpDriverName}
                    onChange={(e) => setTpDriverName(e.target.value)}
                    placeholder="e.g. Ramesh Yadav"
                    className="w-full text-xs px-2.5 py-1.5 border border-slate-300 rounded-md bg-white"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-1">Third-Party Vehicle / Entity</label>
                  <input
                    type="text"
                    value={tpVehicleOrProp}
                    onChange={(e) => setTpVehicleOrProp(e.target.value)}
                    placeholder="e.g. Tata Ace mini-truck"
                    className="w-full text-xs px-2.5 py-1.5 border border-slate-300 rounded-md bg-white"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-medium text-slate-600 mb-1">Third-Party Contact Phone</label>
                  <input
                    type="text"
                    value={tpPhone}
                    onChange={(e) => setTpPhone(e.target.value)}
                    placeholder="e.g. +91 99001 22334"
                    className="w-full text-xs px-2.5 py-1.5 border border-slate-300 rounded-md bg-white"
                  />
                </div>
              </div>
            )}
          </div>

          {/* Document Upload Dropzone */}
          <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-xs font-semibold text-slate-700 uppercase tracking-wider flex items-center gap-2">
              <UploadCloud className="w-4 h-4 text-brand-600" /> Supporting Evidentiary Documents (Optional at FNOL stage)
            </h2>
            <p className="text-[11px] text-slate-500">
              Attach PDFs or images (Policy schedule, Claim form, RC/Deed, Repair estimate, Tax invoice, Police report).
              If not uploaded now, you can upload them from the claim dossier.
            </p>

            <div className="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center hover:border-brand-500 transition-colors bg-slate-50">
              <UploadCloud className="w-8 h-8 text-slate-400 mx-auto mb-2" />
              <p className="text-xs font-semibold text-slate-700">Drag & drop claim documents or click to browse</p>
              <p className="text-[11px] text-slate-400 mt-0.5">Supports PDF, PNG, JPG (up to 25MB each)</p>
              <input
                type="file"
                multiple
                accept=".pdf,.png,.jpg,.jpeg"
                onChange={handleFileChange}
                className="hidden"
                id="file-upload"
              />
              <label
                htmlFor="file-upload"
                className="mt-3 inline-block px-4 py-2 bg-white border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-lg cursor-pointer transition-colors"
              >
                Browse Files
              </label>
            </div>

            {selectedFiles.length > 0 && (
              <div className="space-y-2 pt-2">
                <p className="text-xs font-semibold text-slate-700">Selected Files ({selectedFiles.length}):</p>
                <div className="divide-y divide-slate-100 border border-slate-200 rounded-lg overflow-hidden">
                  {selectedFiles.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between p-3 bg-white text-xs">
                      <div className="flex items-center gap-2.5 truncate max-w-sm">
                        <FileText className="w-4 h-4 text-brand-600 shrink-0" />
                        <span className="font-medium text-slate-800 truncate">{item.file.name}</span>
                        <span className="text-[10px] text-slate-400 shrink-0">({(item.file.size / 1024).toFixed(0)} KB)</span>
                      </div>

                      <div className="flex items-center gap-3">
                        <select
                          value={item.type}
                          onChange={(e) => updateFileType(idx, e.target.value)}
                          className="text-[11px] border border-slate-200 rounded px-2 py-1 bg-slate-50 text-slate-700"
                        >
                          <option value="policy">Policy Schedule</option>
                          <option value="claim_form">Claim Form</option>
                          <option value="rc">Registration (RC)</option>
                          <option value="fir">Police FIR / Incident Report</option>
                          <option value="repair_estimate">Repair Estimate</option>
                          <option value="repair_invoice">Repair Invoice</option>
                          <option value="ownership_proof">Ownership Deed</option>
                          <option value="other">Other Supporting</option>
                        </select>

                        <button
                          type="button"
                          onClick={() => removeFile(idx)}
                          className="text-slate-400 hover:text-rose-600 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Form Actions */}
          <div className="flex items-center justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={() => navigate('/claims')}
              className="px-4 py-2.5 border border-slate-300 text-slate-700 hover:bg-slate-50 text-xs font-semibold rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="px-6 py-2.5 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg transition-colors shadow-sm disabled:opacity-50 flex items-center gap-2"
            >
              {submitting ? (
                <>
                  <span className="w-3.5 h-3.5 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
                  Registering Claim...
                </>
              ) : (
                <>Submit FNOL & Register Claim →</>
              )}
            </button>
          </div>
        </form>
      )}
    </div>
  );
};
