import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  Car, 
  Home, 
  FileText, 
  UploadCloud, 
  CheckCircle2, 
  Clock, 
  AlertCircle, 
  ArrowLeft,
  Calendar,
  MapPin,
  ShieldCheck,
  DollarSign,
  Users,
  RefreshCw,
  PhoneCall,
  FileCheck
} from 'lucide-react';
import { claimsService, documentsService } from '../../services/api';
import { Claim, DocumentDetail } from '../../types';

export const CustomerClaimDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [documents, setDocuments] = useState<DocumentDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadMsg, setUploadMsg] = useState('');
  const [docType, setDocType] = useState('other');

  const fetchClaimData = async () => {
    if (!id) return;
    try {
      setLoading(true);
      const [claimData, docsData] = await Promise.all([
        claimsService.getById(id),
        documentsService.list(id)
      ]);
      setClaim(claimData);
      setDocuments(docsData);
    } catch (e) {
      console.error('Failed to load customer claim details:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchClaimData();
  }, [id]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!id || !e.target.files || e.target.files.length === 0) return;
    try {
      setUploading(true);
      setUploadMsg('');
      const fileList = Array.from(e.target.files);
      await documentsService.upload(id, fileList, docType);
      setUploadMsg('Documents uploaded successfully! Our claims team has been notified.');
      // Refresh documents
      const docs = await documentsService.list(id);
      setDocuments(docs);
    } catch (err: any) {
      console.error('Document upload failed:', err);
      setUploadMsg('Failed to upload document. Please ensure valid file format.');
    } finally {
      setUploading(false);
    }
  };

  const getProgressStep = (status?: string) => {
    switch (status) {
      case 'submitted':
        return 1;
      case 'extracting':
      case 'investigating':
        return 2;
      case 'review_required':
      case 'info_requested':
      case 'documents_required':
      case 'escalated':
        return 3;
      case 'approved_routine':
      case 'closed':
        return 4;
      default:
        return 1;
    }
  };

  const getStatusBadge = (status?: string) => {
    switch (status) {
      case 'submitted':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 border border-blue-200">Submitted</span>;
      case 'extracting':
      case 'investigating':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-indigo-100 text-indigo-800 border border-indigo-200">In Verification</span>;
      case 'review_required':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-amber-100 text-amber-800 border border-amber-200">Under Review</span>;
      case 'info_requested':
      case 'documents_required':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-rose-100 text-rose-800 border border-rose-200 animate-pulse">Action Required: Documents Requested</span>;
      case 'approved_routine':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">Approved & Ready to Settle</span>;
      case 'escalated':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-purple-100 text-purple-800 border border-purple-200">Specialist Review</span>;
      case 'closed':
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800 border border-slate-200">Settled & Closed</span>;
      default:
        return <span className="px-3 py-1 rounded-full text-xs font-semibold bg-slate-100 text-slate-800">{status}</span>;
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-80 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Loading your claim details...</p>
      </div>
    );
  }

  if (!claim) {
    return (
      <div className="max-w-2xl mx-auto py-12 text-center">
        <AlertCircle className="w-12 h-12 text-rose-500 mx-auto mb-3" />
        <h2 className="text-lg font-bold text-slate-900">Claim Record Not Found</h2>
        <p className="text-xs text-slate-500 mt-1">
          This claim may not exist or does not belong to your policyholder account.
        </p>
        <Link
          to="/customer/claims"
          className="inline-flex items-center gap-1.5 mt-4 px-4 py-2 rounded-lg bg-brand-600 text-white text-xs font-semibold"
        >
          <ArrowLeft className="w-4 h-4" /> Return to My Claims
        </Link>
      </div>
    );
  }

  const currentStep = getProgressStep(claim.status);

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Back button and Header */}
      <div>
        <Link
          to="/customer/claims"
          className="inline-flex items-center gap-1 text-xs font-semibold text-brand-600 hover:text-brand-800 mb-3"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> Back to My Claims
        </Link>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 font-mono">
                {claim.claim_number}
              </h1>
              {getStatusBadge(claim.status)}
            </div>
            <p className="text-xs text-slate-500 mt-1">
              Registered on {new Date(claim.created_at).toLocaleDateString()} &bull; Policy #{claim.policy_number}
            </p>
          </div>
          <button
            onClick={fetchClaimData}
            className="p-2 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 self-start transition-colors"
            title="Refresh status"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Visual Stepper Progress Bar */}
      <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
        <h2 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-6">
          Claim Progress Tracker
        </h2>

        <div className="grid grid-cols-4 gap-2 relative text-center">
          {[
            { stepNum: 1, title: 'Submitted', desc: 'FNOL Recorded' },
            { stepNum: 2, title: 'Document Verification', desc: 'Auto Cross-Check' },
            { stepNum: 3, title: 'Officer Assessment', desc: 'Evidence Review' },
            { stepNum: 4, title: 'Resolution', desc: 'Settlement Decision' }
          ].map((s) => {
            const isCompleted = currentStep > s.stepNum || (currentStep === 4 && s.stepNum === 4);
            const isCurrent = currentStep === s.stepNum && currentStep !== 4;
            return (
              <div key={s.stepNum} className="flex flex-col items-center">
                <div
                  className={`w-9 h-9 rounded-full flex items-center justify-center text-xs font-bold transition-all mb-2 ${
                    isCompleted
                      ? 'bg-emerald-600 text-white shadow-md shadow-emerald-500/20'
                      : isCurrent
                      ? 'bg-brand-600 text-white shadow-md shadow-brand-500/20 ring-4 ring-brand-100'
                      : 'bg-slate-100 text-slate-400'
                  }`}
                >
                  {isCompleted ? <CheckCircle2 className="w-5 h-5" /> : s.stepNum}
                </div>
                <div className={`text-xs font-bold ${isCurrent ? 'text-brand-700' : isCompleted ? 'text-emerald-700' : 'text-slate-500'}`}>
                  {s.title}
                </div>
                <div className="text-[11px] text-slate-400 hidden sm:block mt-0.5">
                  {s.desc}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Action Required Callout if status is info_requested */}
      {['info_requested', 'documents_required'].includes(claim.status) && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-start gap-4">
            <AlertCircle className="w-6 h-6 text-rose-600 shrink-0 mt-0.5" />
            <div className="flex-1">
              <h3 className="text-sm font-bold text-rose-900">Action Required: Supporting Documents Requested</h3>
              <p className="text-xs text-rose-800 mt-1 leading-relaxed">
                Our claims assessment officer has reviewed your submission and requested additional documentation (such as an updated invoice, police report, or high-resolution damage photographs) to finalize your settlement.
              </p>
              <div className="mt-3">
                <label className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold cursor-pointer shadow-sm transition-colors">
                  <UploadCloud className="w-4 h-4" />
                  <span>Upload Requested Document Now</span>
                  <input
                    type="file"
                    multiple
                    onChange={handleFileUpload}
                    className="hidden"
                    accept=".pdf,.png,.jpg,.jpeg,.tiff"
                  />
                </label>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Main Grid: Details + Document Center */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Claim Details */}
        <div className="lg:col-span-2 space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <h2 className="text-sm font-bold text-slate-900 border-b border-slate-100 pb-3 mb-4">
              Claim Telemetry & Incident Information
            </h2>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <span className="text-slate-400 block font-medium">Policyholder Name:</span>
                <span className="font-bold text-slate-800">{claim.customer_name}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Policy Reference:</span>
                <span className="font-mono font-bold text-slate-800">{claim.policy_number}</span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Insurance Line:</span>
                <span className="font-semibold text-slate-800 capitalize flex items-center gap-1.5 mt-0.5">
                  {claim.category === 'motor' ? <Car className="w-3.5 h-3.5 text-blue-500" /> : <Home className="w-3.5 h-3.5 text-purple-500" />}
                  {claim.category} Insurance
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Incident Date & Time:</span>
                <span className="font-semibold text-slate-800">
                  {claim.incident_date} {claim.incident_time || ''}
                </span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-400 block font-medium">Location of Occurrence:</span>
                <span className="font-semibold text-slate-800 flex items-center gap-1.5 mt-0.5">
                  <MapPin className="w-3.5 h-3.5 text-slate-400" />
                  {claim.incident_location || 'Not specified'}
                </span>
              </div>
              <div className="sm:col-span-2">
                <span className="text-slate-400 block font-medium">Incident Narrative:</span>
                <p className="mt-1 p-3 bg-slate-50 rounded-lg text-slate-700 leading-relaxed border border-slate-100">
                  {claim.incident_description}
                </p>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Estimated Damage Amount:</span>
                <span className="font-bold text-slate-900 text-sm">
                  ₹{Number(claim.estimated_damage_amount || claim.claim_amount).toLocaleString()}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Claim Amount Submitted:</span>
                <span className="font-bold text-slate-900 text-sm">
                  ₹{Number(claim.claim_amount).toLocaleString()}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Third Party Involved:</span>
                <span className="font-semibold text-slate-800">
                  {claim.third_party_involved ? 'Yes' : 'No'}
                </span>
              </div>
              <div>
                <span className="text-slate-400 block font-medium">Contact Phone:</span>
                <span className="font-semibold text-slate-800">{claim.contact_phone || 'N/A'}</span>
              </div>
            </div>
          </div>

          {/* Transparent Assurance Notice */}
          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 text-xs text-slate-600 flex items-start gap-3">
            <ShieldCheck className="w-5 h-5 text-brand-600 shrink-0 mt-0.5" />
            <div>
              <span className="font-bold text-slate-800">Automated Evidence Verification Assurance</span>
              <p className="mt-0.5 text-slate-500 leading-relaxed">
                ClaimGuard AI verifies documents using optical character recognition (OCR) and evidence traceability. Final claim settlement decisions are made by human certified claims officers.
              </p>
            </div>
          </div>
        </div>

        {/* Right Column: Document Center */}
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3 mb-4">
              <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                <FileCheck className="w-4 h-4 text-brand-600" /> Uploaded Documents ({documents.length})
              </h2>
            </div>

            {uploadMsg && (
              <div className="mb-4 p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs">
                {uploadMsg}
              </div>
            )}

            {documents.length === 0 ? (
              <p className="text-xs text-slate-400 text-center py-6">
                No supporting documents uploaded yet.
              </p>
            ) : (
              <div className="space-y-2 mb-6">
                {documents.map((doc) => (
                  <div key={doc.id} className="p-3 rounded-lg border border-slate-100 bg-slate-50/80 text-xs flex items-center justify-between">
                    <div className="flex items-center gap-2.5 overflow-hidden">
                      <FileText className="w-4 h-4 text-brand-600 shrink-0" />
                      <div className="truncate">
                        <div className="font-semibold text-slate-900 truncate" title={doc.original_filename}>
                          {doc.original_filename}
                        </div>
                        <div className="text-[11px] text-slate-400 capitalize">
                          {doc.document_type.replace('_', ' ')} &bull; {(doc.file_size / 1024).toFixed(1)} KB
                        </div>
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-emerald-100 text-emerald-800 shrink-0">
                      Received
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Document Uploader */}
            <div className="pt-4 border-t border-slate-100 space-y-3">
              <span className="text-xs font-bold text-slate-700 block">
                Upload Additional Evidence
              </span>

              <select
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs font-medium text-slate-700 focus:outline-none focus:border-brand-500"
              >
                <option value="other">Document Type: Other / General</option>
                <option value="repair_invoice">Repair Invoice / Bill</option>
                <option value="repair_estimate">Workshop Repair Estimate</option>
                <option value="rc">Registration Certificate (RC)</option>
                <option value="driving_license">Driver's License</option>
                <option value="photo">Incident Photographs</option>
                <option value="fir">Police FIR / Accident Report</option>
                <option value="incident_report">Incident Report</option>
                <option value="ownership_proof">Property Ownership Proof</option>
              </select>

              <label className="w-full py-2.5 px-4 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs flex items-center justify-center gap-2 cursor-pointer transition-colors border border-slate-200">
                <UploadCloud className="w-4 h-4 text-brand-600" />
                <span>{uploading ? 'Uploading...' : 'Choose File to Upload'}</span>
                <input
                  type="file"
                  multiple
                  disabled={uploading}
                  onChange={handleFileUpload}
                  className="hidden"
                  accept=".pdf,.png,.jpg,.jpeg,.tiff"
                />
              </label>
            </div>
          </div>

          {/* Need help assistance card */}
          <div className="bg-gradient-to-br from-brand-900 to-blue-900 rounded-xl p-5 text-white text-xs shadow-sm">
            <h3 className="font-bold text-sm text-white flex items-center gap-2">
              <PhoneCall className="w-4 h-4 text-brand-300" /> Need Help With Your Claim?
            </h3>
            <p className="mt-1.5 text-brand-100 leading-relaxed">
              Our 24/7 policyholder assistance team is available to help clarify required documents or answer questions about your claim.
            </p>
            <div className="mt-3 pt-3 border-t border-white/10 font-mono text-brand-200">
              Toll-Free: 1800-CLAIM-GUARD
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
