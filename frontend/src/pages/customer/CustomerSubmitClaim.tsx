import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { 
  Car, 
  Home, 
  UploadCloud, 
  FileText, 
  CheckCircle2, 
  Trash2, 
  AlertCircle,
  Phone,
  Mail,
  MapPin,
  Clock,
  Calendar,
  Users,
  DollarSign,
  ArrowRight,
  ArrowLeft,
  ShieldCheck,
  Sparkles,
  Info
} from 'lucide-react';
import { claimsService, documentsService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { FNOLResponse } from '../../types';

export const CustomerSubmitClaim: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [step, setStep] = useState<number>(1);
  const [loading, setLoading] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string>('');
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [submissionResult, setSubmissionResult] = useState<FNOLResponse | null>(null);

  // Form Data State
  const [category, setCategory] = useState<'motor' | 'property'>('motor');
  const [customerName, setCustomerName] = useState(user?.full_name || 'Rajesh Kumar');
  const [contactEmail, setContactEmail] = useState(user?.email || 'customer@claimguard.ai');
  const [contactPhone, setContactPhone] = useState('+91 98201 44552');
  const [policyNumber, setPolicyNumber] = useState('POL-MOT-2026-9011');
  
  // Incident Telemetry
  const [incidentDate, setIncidentDate] = useState('2026-10-12');
  const [incidentTime, setIncidentTime] = useState('14:30');
  const [incidentLocation, setIncidentLocation] = useState('Western Express Highway, Andheri Flyover, Mumbai');
  const [incidentDescription, setIncidentDescription] = useState('Vehicle collision on Western Express Highway while turning left during moderate afternoon traffic.');
  
  // Financial & Third Party
  const [estimatedDamage, setEstimatedDamage] = useState<number | ''>(45000);
  const [claimAmount, setClaimAmount] = useState<number | ''>(43500);
  const [thirdPartyInvolved, setThirdPartyInvolved] = useState<boolean>(false);
  const [thirdPartyDetails, setThirdPartyDetails] = useState('');
  
  // Vehicle / Property specifics
  const [vehicleReg, setVehicleReg] = useState('MH02CB4510');
  const [vehicleModel, setVehicleModel] = useState('Maruti Suzuki Swift');
  const [propertyAddress, setPropertyAddress] = useState('Flat 402, Sea Green Apts, Worli, Mumbai');
  
  // Document Uploads
  const [uploadedFiles, setUploadedFiles] = useState<Array<{ file: File; type: string }>>([]);
  const [currentDocType, setCurrentDocType] = useState<string>('other');

  // Declaration
  const [declarationAgreed, setDeclarationAgreed] = useState<boolean>(false);

  // Quick Preset Scenarios for demonstration
  const loadScenario = (type: 'motor' | 'property') => {
    if (type === 'motor') {
      setCategory('motor');
      setPolicyNumber('POL-MOT-2026-9011');
      setCustomerName(user?.full_name || 'Rajesh Kumar');
      setContactEmail(user?.email || 'customer@claimguard.ai');
      setContactPhone('+91 98201 44552');
      setIncidentDate('2026-10-12');
      setIncidentTime('14:30');
      setIncidentLocation('Western Express Highway, Andheri Flyover, Mumbai');
      setIncidentDescription('Vehicle collision on Western Express Highway while turning left during moderate traffic.');
      setEstimatedDamage(45000);
      setClaimAmount(43500);
      setVehicleReg('MH02CB4510');
      setVehicleModel('Maruti Suzuki Swift');
      setThirdPartyInvolved(false);
      setThirdPartyDetails('');
    } else {
      setCategory('property');
      setPolicyNumber('POL-PROP-2026-8801');
      setCustomerName(user?.full_name || 'Dr. Sunita Deshmukh');
      setContactEmail(user?.email || 'customer@claimguard.ai');
      setContactPhone('+91 98220 11994');
      setIncidentDate('2026-09-14');
      setIncidentTime('03:15');
      setIncidentLocation('Shop 12, Phoenix Marketcity Commercial Wing, Pune');
      setIncidentDescription('Electrical short-circuit in ceiling HVAC duct resulting in smoke and water damage from sprinkler discharge.');
      setEstimatedDamage(280000);
      setClaimAmount(275000);
      setPropertyAddress('Shop 12, Phoenix Marketcity Commercial Wing, Pune');
      setThirdPartyInvolved(false);
      setThirdPartyDetails('');
    }
  };

  const getRequiredDocs = () => {
    if (category === 'motor') {
      return [
        { type: 'rc_book', label: 'Vehicle Registration Certificate (RC)' },
        { type: 'driving_license', label: 'Driver\'s License of Insured' },
        { type: 'repair_estimate', label: 'Authorized Workshop Repair Estimate' },
        { type: 'repair_invoice', label: 'Final Repair Invoice / Bill' },
        { type: 'incident_photos', label: 'Accident Scene & Vehicle Damage Photos' },
        { type: 'fir_report', label: 'Police FIR (Required if Third-Party involved)' }
      ];
    } else {
      return [
        { type: 'ownership_deed', label: 'Property Title Deed / Lease Agreement' },
        { type: 'damage_assessment', label: 'Contractor Damage Assessment & Estimate' },
        { type: 'repair_invoice', label: 'Repair & Remediation Invoices' },
        { type: 'fire_report', label: 'Fire Service Incident Report' },
        { type: 'incident_photos', label: 'Structural & Inventory Damage Photos' }
      ];
    }
  };

  const validateCurrentStep = (): boolean => {
    const errors: Record<string, string> = {};
    if (step === 1) {
      if (!customerName.trim()) errors.customerName = 'Customer name is required';
      if (!policyNumber.trim()) errors.policyNumber = 'Policy number is required';
      if (!contactEmail.trim()) errors.contactEmail = 'Email is required';
      if (!contactPhone.trim()) errors.contactPhone = 'Phone number is required';
      if (category === 'motor' && !vehicleReg.trim()) errors.vehicleReg = 'Vehicle registration is required';
      if (category === 'property' && !propertyAddress.trim()) errors.propertyAddress = 'Property address is required';
    } else if (step === 2) {
      if (!incidentDate) errors.incidentDate = 'Incident date is required';
      if (!incidentLocation.trim()) errors.incidentLocation = 'Incident location is required';
      if (!incidentDescription.trim() || incidentDescription.trim().length < 15) {
        errors.incidentDescription = 'Please describe the incident in at least 15 characters';
      }
    } else if (step === 3) {
      if (!estimatedDamage || Number(estimatedDamage) <= 0) {
        errors.estimatedDamage = 'Please provide a valid estimated damage amount';
      }
      if (thirdPartyInvolved && !thirdPartyDetails.trim()) {
        errors.thirdPartyDetails = 'Please specify third-party vehicle/party details';
      }
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleNext = () => {
    if (validateCurrentStep()) {
      setStep((prev) => Math.min(prev + 1, 5));
    }
  };

  const handleBack = () => {
    setStep((prev) => Math.max(prev - 1, 1));
  };

  const handleFileAdd = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const newFiles = Array.from(e.target.files).map((f) => ({
        file: f,
        type: currentDocType
      }));
      setUploadedFiles((prev) => [...prev, ...newFiles]);
    }
  };

  const handleRemoveFile = (index: number) => {
    setUploadedFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSubmit = async () => {
    if (!declarationAgreed) {
      setErrorMsg('You must certify the accuracy of your submission by checking the declaration.');
      return;
    }

    setLoading(true);
    setErrorMsg('');

    const payload = {
      customer_name: customerName.trim(),
      contact_email: contactEmail.trim(),
      contact_phone: contactPhone.trim(),
      policy_number: policyNumber.trim(),
      category,
      incident_date: incidentDate,
      incident_time: incidentTime.trim() || undefined,
      incident_location: incidentLocation.trim(),
      incident_description: incidentDescription.trim(),
      estimated_damage_amount: Number(estimatedDamage),
      claim_amount: claimAmount ? Number(claimAmount) : Number(estimatedDamage),
      third_party_involved: thirdPartyInvolved,
      third_party_details: thirdPartyInvolved ? { details: thirdPartyDetails.trim() } : {},
      details: category === 'motor' 
        ? { vehicle_registration: vehicleReg.trim(), vehicle_model: vehicleModel.trim() }
        : { property_address: propertyAddress.trim() }
    };

    try {
      // 1. Submit FNOL intake
      const fnolRes = await claimsService.submitFNOL(payload);

      // 2. Upload supporting documents if attached
      if (uploadedFiles.length > 0) {
        for (const item of uploadedFiles) {
          await documentsService.upload(fnolRes.claim_id, [item.file], item.type);
        }
      }

      setSubmissionResult(fnolRes);
    } catch (err: any) {
      console.error('FNOL submission error:', err);
      const detail = err.response?.data?.detail;
      if (typeof detail === 'string') {
        setErrorMsg(detail);
      } else if (Array.isArray(detail)) {
        setErrorMsg(detail.map((e: any) => `${e.loc?.join('.')}: ${e.msg}`).join(', '));
      } else {
        setErrorMsg('Failed to complete FNOL intake. Please check your submission.');
      }
    } finally {
      setLoading(false);
    }
  };

  // If submitted successfully, show confirmation screen
  if (submissionResult) {
    return (
      <div className="max-w-2xl mx-auto bg-white rounded-2xl border border-slate-200 p-8 shadow-xl text-center">
        <div className="w-16 h-16 rounded-2xl bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto mb-4">
          <CheckCircle2 className="w-10 h-10" />
        </div>
        <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold mb-2">
          <ShieldCheck className="w-4 h-4" /> Claim Registered Successfully
        </div>
        <h2 className="text-2xl font-bold text-slate-900 tracking-tight">First Notice of Loss Accepted</h2>
        <p className="text-sm text-slate-500 mt-2 max-w-md mx-auto">
          Your claim has been assigned a unique tracking reference number. An insurance assessment officer will begin document verification.
        </p>

        {/* Claim ID highlight card */}
        <div className="my-6 p-4 rounded-xl bg-slate-50 border border-slate-200 text-left font-mono">
          <div className="flex justify-between items-center py-1 border-b border-slate-200/80">
            <span className="text-xs text-slate-500 font-sans">Claim Tracking ID:</span>
            <span className="text-sm font-bold text-brand-700">{submissionResult.claim_number}</span>
          </div>
          <div className="flex justify-between items-center py-1 border-b border-slate-200/80">
            <span className="text-xs text-slate-500 font-sans">Policy Number:</span>
            <span className="text-xs font-semibold text-slate-800">{submissionResult.policy_number}</span>
          </div>
          <div className="flex justify-between items-center py-1 border-b border-slate-200/80">
            <span className="text-xs text-slate-500 font-sans">Insurance Line:</span>
            <span className="text-xs font-semibold text-slate-800 capitalize">{submissionResult.category} Insurance</span>
          </div>
          <div className="flex justify-between items-center py-1">
            <span className="text-xs text-slate-500 font-sans">Initial Status:</span>
            <span className="text-xs font-bold text-blue-600">Submitted - Under Initial Review</span>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row justify-center gap-3">
          <Link
            to={`/customer/claims/${submissionResult.claim_id}`}
            className="px-6 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-500 text-white font-semibold text-sm shadow-md transition-all flex items-center justify-center gap-2"
          >
            Track Claim Progress <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            to="/customer/dashboard"
            className="px-6 py-2.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-sm transition-all flex items-center justify-center"
          >
            Return to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Title & Presets Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Submit First Notice of Loss (FNOL)</h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
            Step-by-step claims intake. Follow the wizard to report your insurance claim with supporting evidence.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider hidden sm:inline">Demo Presets:</span>
          <button
            type="button"
            onClick={() => loadScenario('motor')}
            className="px-3 py-1.5 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-700 text-xs font-semibold border border-blue-200 flex items-center gap-1.5 transition-colors"
          >
            <Car className="w-3.5 h-3.5" /> Motor Preset
          </button>
          <button
            type="button"
            onClick={() => loadScenario('property')}
            className="px-3 py-1.5 rounded-lg bg-purple-50 hover:bg-purple-100 text-purple-700 text-xs font-semibold border border-purple-200 flex items-center gap-1.5 transition-colors"
          >
            <Home className="w-3.5 h-3.5" /> Property Preset
          </button>
        </div>
      </div>

      {/* Stepper Header */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 shadow-sm">
        <div className="flex justify-between items-center text-xs font-semibold text-slate-500">
          {[
            { num: 1, title: 'Policy & Contact' },
            { num: 2, title: 'Incident Telemetry' },
            { num: 3, title: 'Damage & Liability' },
            { num: 4, title: 'Evidence Upload' },
            { num: 5, title: 'Review & Submit' }
          ].map((s) => (
            <div
              key={s.num}
              onClick={() => s.num < step && setStep(s.num)}
              className={`flex items-center gap-2 cursor-pointer ${
                step === s.num
                  ? 'text-brand-600 font-bold'
                  : step > s.num
                  ? 'text-emerald-600'
                  : 'text-slate-400'
              }`}
            >
              <div
                className={`w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold transition-all ${
                  step === s.num
                    ? 'bg-brand-600 text-white shadow-md shadow-brand-500/20'
                    : step > s.num
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-slate-100 text-slate-400'
                }`}
              >
                {step > s.num ? <CheckCircle2 className="w-4 h-4" /> : s.num}
              </div>
              <span className="hidden md:inline">{s.title}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Form Error Banner */}
      {errorMsg && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 text-rose-600" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Wizard Content Card */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 sm:p-8 shadow-sm">
        {/* STEP 1: Policy & Customer Info */}
        {step === 1 && (
          <div className="space-y-6">
            <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
              Step 1: Policyholder & Coverage Details
            </h2>

            {/* Insurance Category Selector */}
            <div>
              <label className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-2">
                Insurance Line
              </label>
              <div className="grid grid-cols-2 gap-4">
                <button
                  type="button"
                  onClick={() => setCategory('motor')}
                  className={`p-4 rounded-xl border text-left flex items-center gap-3 transition-all ${
                    category === 'motor'
                      ? 'border-brand-500 bg-brand-50/50 text-brand-900 shadow-sm'
                      : 'border-slate-200 hover:border-slate-300 text-slate-700'
                  }`}
                >
                  <div className={`p-2 rounded-lg ${category === 'motor' ? 'bg-brand-600 text-white' : 'bg-slate-100 text-slate-500'}`}>
                    <Car className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="font-bold text-sm">Motor Insurance</div>
                    <div className="text-xs text-slate-500">Private vehicle, collision, third-party</div>
                  </div>
                </button>

                <button
                  type="button"
                  onClick={() => setCategory('property')}
                  className={`p-4 rounded-xl border text-left flex items-center gap-3 transition-all ${
                    category === 'property'
                      ? 'border-purple-500 bg-purple-50/50 text-purple-900 shadow-sm'
                      : 'border-slate-200 hover:border-slate-300 text-slate-700'
                  }`}
                >
                  <div className={`p-2 rounded-lg ${category === 'property' ? 'bg-purple-600 text-white' : 'bg-slate-100 text-slate-500'}`}>
                    <Home className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="font-bold text-sm">Property Insurance</div>
                    <div className="text-xs text-slate-500">Commercial, residential, fire, water</div>
                  </div>
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Policyholder Full Name *
                </label>
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  placeholder="e.g. Rajesh Kumar"
                />
                {fieldErrors.customerName && <p className="text-xs text-rose-500 mt-1">{fieldErrors.customerName}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Insurance Policy Number *
                </label>
                <input
                  type="text"
                  value={policyNumber}
                  onChange={(e) => setPolicyNumber(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm font-mono text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  placeholder="e.g. POL-MOT-2026-9011"
                />
                {fieldErrors.policyNumber && <p className="text-xs text-rose-500 mt-1">{fieldErrors.policyNumber}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Contact Email *
                </label>
                <input
                  type="email"
                  value={contactEmail}
                  onChange={(e) => setContactEmail(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  placeholder="name@example.com"
                />
                {fieldErrors.contactEmail && <p className="text-xs text-rose-500 mt-1">{fieldErrors.contactEmail}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Contact Phone Number *
                </label>
                <input
                  type="text"
                  value={contactPhone}
                  onChange={(e) => setContactPhone(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  placeholder="+91 98201 44552"
                />
                {fieldErrors.contactPhone && <p className="text-xs text-rose-500 mt-1">{fieldErrors.contactPhone}</p>}
              </div>

              {category === 'motor' ? (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      Vehicle Registration Number *
                    </label>
                    <input
                      type="text"
                      value={vehicleReg}
                      onChange={(e) => setVehicleReg(e.target.value)}
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm font-mono text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                      placeholder="e.g. MH02CB4510"
                    />
                    {fieldErrors.vehicleReg && <p className="text-xs text-rose-500 mt-1">{fieldErrors.vehicleReg}</p>}
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      Vehicle Make & Model
                    </label>
                    <input
                      type="text"
                      value={vehicleModel}
                      onChange={(e) => setVehicleModel(e.target.value)}
                      className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                      placeholder="e.g. Maruti Suzuki Swift"
                    />
                  </div>
                </>
              ) : (
                <div className="sm:col-span-2">
                  <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                    Insured Property Address *
                  </label>
                  <input
                    type="text"
                    value={propertyAddress}
                    onChange={(e) => setPropertyAddress(e.target.value)}
                    className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                    placeholder="e.g. Flat 402, Sea Green Apts, Worli, Mumbai"
                  />
                  {fieldErrors.propertyAddress && <p className="text-xs text-rose-500 mt-1">{fieldErrors.propertyAddress}</p>}
                </div>
              )}
            </div>
          </div>
        )}

        {/* STEP 2: Incident Telemetry */}
        {step === 2 && (
          <div className="space-y-6">
            <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
              Step 2: Incident Telemetry & Location
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Date of Incident *
                </label>
                <div className="relative">
                  <Calendar className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="date"
                    value={incidentDate}
                    onChange={(e) => setIncidentDate(e.target.value)}
                    className="w-full pl-10 pr-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  />
                </div>
                {fieldErrors.incidentDate && <p className="text-xs text-rose-500 mt-1">{fieldErrors.incidentDate}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Time of Incident (Approximate)
                </label>
                <div className="relative">
                  <Clock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="time"
                    value={incidentTime}
                    onChange={(e) => setIncidentTime(e.target.value)}
                    className="w-full pl-10 pr-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                  />
                </div>
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Exact Location of Occurrence *
                </label>
                <div className="relative">
                  <MapPin className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="text"
                    value={incidentLocation}
                    onChange={(e) => setIncidentLocation(e.target.value)}
                    className="w-full pl-10 pr-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                    placeholder="e.g. Western Express Highway, Andheri Flyover, Mumbai"
                  />
                </div>
                {fieldErrors.incidentLocation && <p className="text-xs text-rose-500 mt-1">{fieldErrors.incidentLocation}</p>}
              </div>

              <div className="sm:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Incident Narrative & Description *
                </label>
                <textarea
                  rows={4}
                  value={incidentDescription}
                  onChange={(e) => setIncidentDescription(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500 leading-relaxed"
                  placeholder="Detail how the accident or damage occurred, weather conditions, sequence of events..."
                />
                {fieldErrors.incidentDescription && (
                  <p className="text-xs text-rose-500 mt-1">{fieldErrors.incidentDescription}</p>
                )}
              </div>
            </div>
          </div>
        )}

        {/* STEP 3: Damage & Financial */}
        {step === 3 && (
          <div className="space-y-6">
            <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
              Step 3: Damage Assessment & Third-Party Details
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Estimated Repair / Damage Amount (₹) *
                </label>
                <div className="relative">
                  <DollarSign className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="number"
                    value={estimatedDamage}
                    onChange={(e) => setEstimatedDamage(e.target.value ? Number(e.target.value) : '')}
                    className="w-full pl-10 pr-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm font-semibold text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                    placeholder="45000"
                  />
                </div>
                {fieldErrors.estimatedDamage && <p className="text-xs text-rose-500 mt-1">{fieldErrors.estimatedDamage}</p>}
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                  Claimed Amount (₹)
                </label>
                <div className="relative">
                  <DollarSign className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                  <input
                    type="number"
                    value={claimAmount}
                    onChange={(e) => setClaimAmount(e.target.value ? Number(e.target.value) : '')}
                    className="w-full pl-10 pr-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-lg text-sm font-semibold text-slate-900 focus:bg-white focus:outline-none focus:border-brand-500"
                    placeholder="43500"
                  />
                </div>
              </div>

              {/* Third Party Involved Toggle */}
              <div className="sm:col-span-2 p-4 rounded-xl bg-slate-50 border border-slate-200">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-sm font-bold text-slate-900">Was a Third Party Involved?</span>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Check if other vehicles, pedestrians, or adjacent property owners were involved in this incident.
                    </p>
                  </div>
                  <label className="relative inline-flex items-center cursor-pointer">
                    <input
                      type="checkbox"
                      checked={thirdPartyInvolved}
                      onChange={(e) => setThirdPartyInvolved(e.target.checked)}
                      className="sr-only peer"
                    />
                    <div className="w-11 h-6 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-brand-600"></div>
                  </label>
                </div>

                {thirdPartyInvolved && (
                  <div className="mt-4 pt-4 border-t border-slate-200">
                    <label className="block text-xs font-semibold text-slate-700 mb-1.5">
                      Third-Party Contact & Vehicle Details *
                    </label>
                    <textarea
                      rows={2}
                      value={thirdPartyDetails}
                      onChange={(e) => setThirdPartyDetails(e.target.value)}
                      className="w-full px-3.5 py-2.5 bg-white border border-slate-200 rounded-lg text-sm text-slate-900 focus:outline-none focus:border-brand-500"
                      placeholder="Vehicle reg number, driver name, insurance details or damages..."
                    />
                    {fieldErrors.thirdPartyDetails && (
                      <p className="text-xs text-rose-500 mt-1">{fieldErrors.thirdPartyDetails}</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {/* STEP 4: Document Upload */}
        {step === 4 && (
          <div className="space-y-6">
            <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
              Step 4: Supporting Document Checklist
            </h2>

            {/* Checklist guide */}
            <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 text-xs text-blue-900">
              <span className="font-bold">Required Documents for {category === 'motor' ? 'Motor' : 'Property'} Claims:</span>
              <ul className="mt-2 grid grid-cols-1 sm:grid-cols-2 gap-1.5 list-disc list-inside text-blue-800">
                {getRequiredDocs().map((d) => (
                  <li key={d.type}>{d.label}</li>
                ))}
              </ul>
            </div>

            {/* Upload Selector */}
            <div className="p-4 rounded-xl border border-dashed border-slate-300 bg-slate-50 flex flex-col items-center justify-center text-center">
              <UploadCloud className="w-10 h-10 text-brand-600 mb-2" />
              <p className="text-sm font-semibold text-slate-800">Upload Evidence Document</p>
              <p className="text-xs text-slate-500 mt-0.5">Supports PDF, PNG, JPG, JPEG, TIFF (Max 25MB each)</p>

              <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
                <select
                  value={currentDocType}
                  onChange={(e) => setCurrentDocType(e.target.value)}
                  className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs font-medium text-slate-800 focus:outline-none focus:border-brand-500"
                >
                  <option value="other">Document Type: Other / General</option>
                  {getRequiredDocs().map((d) => (
                    <option key={d.type} value={d.type}>{d.label}</option>
                  ))}
                </select>

                <label className="px-4 py-2 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-semibold text-xs cursor-pointer shadow-sm transition-colors">
                  <span>Browse File</span>
                  <input
                    type="file"
                    multiple
                    onChange={handleFileAdd}
                    className="hidden"
                    accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp"
                  />
                </label>
              </div>
            </div>

            {/* Uploaded File List */}
            {uploadedFiles.length > 0 && (
              <div className="space-y-2">
                <p className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                  Attached Files ({uploadedFiles.length})
                </p>
                <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 overflow-hidden bg-white">
                  {uploadedFiles.map((item, idx) => (
                    <div key={idx} className="p-3.5 flex items-center justify-between text-xs hover:bg-slate-50">
                      <div className="flex items-center gap-3">
                        <FileText className="w-4 h-4 text-brand-600" />
                        <div>
                          <span className="font-semibold text-slate-900">{item.file.name}</span>
                          <span className="text-slate-400 ml-2">({(item.file.size / 1024).toFixed(1)} KB)</span>
                          <div className="text-[11px] text-brand-600 capitalize">Type: {item.type.replace('_', ' ')}</div>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleRemoveFile(idx)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 rounded transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* STEP 5: Review & Submit */}
        {step === 5 && (
          <div className="space-y-6">
            <h2 className="text-base font-bold text-slate-900 border-b border-slate-100 pb-3">
              Step 5: Review Claim Summary & Certify
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs bg-slate-50 p-4 rounded-xl border border-slate-200">
              <div>
                <span className="text-slate-500 block">Policyholder Name:</span>
                <span className="font-bold text-slate-900">{customerName}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Policy Number:</span>
                <span className="font-mono font-bold text-slate-900">{policyNumber}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Line of Insurance:</span>
                <span className="font-semibold text-slate-900 capitalize">{category} Insurance</span>
              </div>
              <div>
                <span className="text-slate-500 block">Incident Date & Time:</span>
                <span className="font-semibold text-slate-900">{incidentDate} {incidentTime}</span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-500 block">Location:</span>
                <span className="font-semibold text-slate-900">{incidentLocation}</span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-500 block">Incident Description:</span>
                <span className="text-slate-800">{incidentDescription}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Estimated Damage:</span>
                <span className="font-bold text-slate-900">₹{Number(estimatedDamage).toLocaleString()}</span>
              </div>
              <div>
                <span className="text-slate-500 block">Supporting Files Attached:</span>
                <span className="font-semibold text-brand-700">{uploadedFiles.length} file(s)</span>
              </div>
            </div>

            {/* Declaration Checkbox */}
            <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-200">
              <label className="flex items-start gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={declarationAgreed}
                  onChange={(e) => setDeclarationAgreed(e.target.checked)}
                  className="mt-1 w-4 h-4 text-brand-600 rounded border-slate-300 focus:ring-brand-500"
                />
                <span className="text-xs text-slate-700 leading-relaxed">
                  I hereby declare that the statements made herein and all attached documents are true, complete, and accurate to the best of my knowledge. I understand that misstatements or false submissions may result in claim rejection and legal inquiry.
                </span>
              </label>
            </div>
          </div>
        )}

        {/* Navigation Buttons */}
        <div className="mt-8 pt-4 border-t border-slate-100 flex items-center justify-between">
          {step > 1 ? (
            <button
              type="button"
              onClick={handleBack}
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs flex items-center gap-1.5 transition-colors"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Previous Step
            </button>
          ) : <div />}

          {step < 5 ? (
            <button
              type="button"
              onClick={handleNext}
              className="px-6 py-2.5 rounded-lg bg-brand-600 hover:bg-brand-500 text-white font-semibold text-xs flex items-center gap-1.5 shadow-md shadow-brand-500/20 transition-all"
            >
              Continue <ArrowRight className="w-3.5 h-3.5" />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSubmit}
              disabled={loading}
              className="px-8 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white font-bold text-xs flex items-center gap-2 shadow-md shadow-emerald-600/20 disabled:opacity-50 transition-all"
            >
              {loading ? (
                <>
                  <span className="w-3.5 h-3.5 rounded-full border-2 border-white border-t-transparent animate-spin" />
                  Registering Claim...
                </>
              ) : (
                <>
                  <ShieldCheck className="w-4 h-4" /> Submit Claim to ClaimGuard
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
