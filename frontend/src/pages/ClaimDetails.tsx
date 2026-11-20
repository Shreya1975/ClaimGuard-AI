import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  Car, 
  Home, 
  FileText, 
  UploadCloud, 
  Bot, 
  CheckCircle2, 
  AlertTriangle, 
  ShieldAlert, 
  History, 
  UserCheck, 
  RefreshCw,
  Trash2
} from 'lucide-react';
import { claimsService, documentsService, investigationService } from '../services/api';
import { Claim, DocumentDetail } from '../types';

export const ClaimDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [claim, setClaim] = useState<Claim | null>(null);
  const [documents, setDocuments] = useState<DocumentDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [investigating, setInvestigating] = useState(false);
  const [docType, setDocType] = useState('other');

  const loadClaimData = async () => {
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
      console.error('Failed to load claim:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadClaimData();
  }, [id]);

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (!id || !e.target.files?.length) return;
    try {
      setUploading(true);
      const files = Array.from(e.target.files);
      await documentsService.upload(id, files, docType);
      await loadClaimData();
    } catch (err) {
      console.error('Failed to upload documents:', err);
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteDoc = async (docId: number) => {
    if (!window.confirm('Are you sure you want to delete this document?')) return;
    try {
      await documentsService.delete(docId);
      await loadClaimData();
    } catch (err) {
      console.error('Delete doc failed:', err);
    }
  };

  const handleTriggerInvestigation = async () => {
    if (!id) return;
    try {
      setInvestigating(true);
      await investigationService.trigger(id);
      window.location.href = `/claims/${id}/investigation`;
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to trigger investigation');
      setInvestigating(false);
    }
  };

  if (loading && !claim) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-3 text-slate-500">
        <RefreshCw className="w-8 h-8 animate-spin text-brand-600" />
        <p className="text-sm">Loading Claim Dossier...</p>
      </div>
    );
  }

  if (!claim) {
    return (
      <div className="text-center py-12 text-slate-500">
        <p>Claim record not found.</p>
        <Link to="/claims" className="text-brand-600 text-xs font-semibold mt-2 inline-block">← Back to Claims Directory</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Header Card */}
      <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="font-mono text-xs font-bold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
              {claim.claim_number}
            </span>
            <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold capitalize ${
              claim.status === 'review_required' 
                ? 'bg-amber-50 text-amber-700 border border-amber-200'
                : claim.status === 'approved_routine'
                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                : claim.status === 'escalated'
                ? 'bg-purple-50 text-purple-700 border border-purple-200'
                : 'bg-slate-100 text-slate-700'
            }`}>
              {claim.status.replace('_', ' ')}
            </span>
          </div>
          <h1 className="text-xl font-bold text-slate-900">{claim.customer_name}</h1>
          <p className="text-xs text-slate-500 mt-0.5">Policy #{claim.policy_number} • Incident: {claim.incident_date}</p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to={`/claims/${id}/audit`}
            className="flex items-center gap-1.5 px-3 py-2 text-xs font-medium border border-slate-200 rounded-lg text-slate-700 hover:bg-slate-50"
          >
            <History className="w-3.5 h-3.5 text-slate-500" />
            Audit Trail
          </Link>
          <button
            onClick={handleTriggerInvestigation}
            disabled={investigating || documents.length === 0}
            className="flex items-center gap-2 px-4 py-2 text-xs font-semibold bg-brand-600 hover:bg-brand-500 text-white rounded-lg shadow-sm shadow-brand-900/20 disabled:opacity-60"
          >
            <Bot className={`w-4 h-4 ${investigating ? 'animate-bounce' : ''}`} />
            {investigating ? 'Executing 5 Agents...' : 'Run AI Investigation →'}
          </button>
        </div>
      </div>

      {/* Sub-Navigation Tabs */}
      <div className="flex items-center gap-2 border-b border-slate-200 pb-2 text-xs font-medium">
        <Link to={`/claims/${id}`} className="px-3 py-1.5 rounded-lg bg-brand-600 text-white font-semibold">Overview & Documents</Link>
        <Link to={`/claims/${id}/investigation`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">AI Investigation Dossier</Link>
        <Link to={`/claims/${id}/risk`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Risk Assessment</Link>
        <Link to={`/claims/${id}/review`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Human Officer Review</Link>
        <Link to={`/claims/${id}/audit`} className="px-3 py-1.5 rounded-lg text-slate-600 hover:bg-slate-100">Audit History</Link>
      </div>

      {/* Grid: Claim Particulars + Documents */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Claim Details */}
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <h2 className="text-xs font-bold text-slate-500 uppercase tracking-wider">Claim Information</h2>
          
          <div className="space-y-3 text-xs">
            <div>
              <span className="text-slate-400 block mb-0.5">Insurance Category</span>
              <span className="font-semibold text-slate-800 uppercase flex items-center gap-1.5">
                {claim.category === 'motor' ? <Car className="w-3.5 h-3.5 text-brand-600" /> : <Home className="w-3.5 h-3.5 text-indigo-600" />}
                {claim.category} Insurance
              </span>
            </div>

            <div>
              <span className="text-slate-400 block mb-0.5">Claimed Amount</span>
              <span className="font-mono text-base font-bold text-slate-900">
                INR {claim.claim_amount.toLocaleString('en-IN', { minimumFractionDigits: 2 })}
              </span>
            </div>

            <div>
              <span className="text-slate-400 block mb-0.5">Incident Date</span>
              <span className="font-medium text-slate-800">{claim.incident_date}</span>
            </div>

            {claim.category === 'motor' ? (
              <>
                <div>
                  <span className="text-slate-400 block mb-0.5">Vehicle Registration</span>
                  <span className="font-mono font-semibold text-brand-700 bg-brand-50 px-2 py-0.5 rounded">
                    {claim.details?.vehicle_registration || 'Not Declared'}
                  </span>
                </div>
                <div>
                  <span className="text-slate-400 block mb-0.5">Vehicle Model</span>
                  <span className="font-medium text-slate-800">{claim.details?.vehicle_model || 'Standard LMV'}</span>
                </div>
              </>
            ) : (
              <>
                <div>
                  <span className="text-slate-400 block mb-0.5">Property Site Address</span>
                  <span className="font-medium text-slate-800">{claim.details?.property_address || 'Not Declared'}</span>
                </div>
                <div>
                  <span className="text-slate-400 block mb-0.5">Property Type</span>
                  <span className="font-medium text-slate-800">{claim.details?.property_type || 'Residential'}</span>
                </div>
              </>
            )}

            <div>
              <span className="text-slate-400 block mb-0.5">Reported Narrative</span>
              <p className="text-slate-700 bg-slate-50 p-2.5 rounded-lg border border-slate-100 leading-relaxed">
                {claim.incident_description}
              </p>
            </div>
          </div>
        </div>

        {/* Right Column (2 cols wide): Supporting Documents & OCR */}
        <div className="lg:col-span-2 space-y-6">
          {/* Documents Card */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Ingested Supporting Documents ({documents.length})</h2>
                <p className="text-xs text-slate-500">Processed by PyMuPDF and Tesseract OCR engine</p>
              </div>

              {/* Upload trigger */}
              <div className="flex items-center gap-2">
                <select
                  value={docType}
                  onChange={(e) => setDocType(e.target.value)}
                  className="text-xs py-1.5 px-2 border border-slate-200 rounded-md bg-slate-50 text-slate-700"
                >
                  <option value="policy">Policy</option>
                  <option value="claim_form">Claim Form</option>
                  <option value="rc">RC</option>
                  <option value="fir">FIR</option>
                  <option value="repair_estimate">Estimate</option>
                  <option value="repair_invoice">Invoice</option>
                  <option value="ownership_proof">Title Deed</option>
                  <option value="incident_report">Surveyor Report</option>
                  <option value="other">Other</option>
                </select>

                <label className="cursor-pointer inline-flex items-center gap-1.5 px-3 py-1.5 bg-brand-50 hover:bg-brand-100 text-brand-700 rounded-lg text-xs font-semibold transition-colors">
                  <UploadCloud className="w-3.5 h-3.5" />
                  {uploading ? 'Uploading...' : 'Attach Doc'}
                  <input type="file" multiple onChange={handleFileUpload} className="hidden" />
                </label>
              </div>
            </div>

            {documents.length === 0 ? (
              <div className="text-center py-8 text-slate-400 text-xs">
                No documents uploaded yet. Please attach policy schedule, claim forms, or invoices to proceed with multi-agent investigation.
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {documents.map((doc) => (
                  <div key={doc.id} className="py-3 flex items-center justify-between gap-4">
                    <div className="flex items-center gap-3 truncate">
                      <div className="p-2 rounded-lg bg-slate-100 text-slate-600">
                        <FileText className="w-4 h-4 text-brand-600" />
                      </div>
                      <div className="truncate">
                        <div className="font-medium text-xs text-slate-800 truncate">{doc.original_filename}</div>
                        <div className="text-[11px] text-slate-400 flex items-center gap-2 mt-0.5">
                          <span className="capitalize font-semibold text-brand-600">{doc.document_type.replace('_', ' ')}</span>
                          <span>•</span>
                          <span>{(doc.file_size / 1024).toFixed(0)} KB</span>
                          {doc.is_ocr_applied && (
                            <>
                              <span>•</span>
                              <span className="text-amber-600 font-semibold">OCR Processed</span>
                            </>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="text-[11px] text-slate-400">
                        {doc.extracted_fields?.length || 0} fields
                      </span>
                      <button
                        onClick={() => handleDeleteDoc(doc.id)}
                        className="p-1.5 text-slate-400 hover:text-rose-500 rounded"
                        title="Delete Document"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Extracted Fields Summary */}
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Extracted Structured Entities (Agent 1 Output)</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead>
                  <tr className="bg-slate-50 text-[11px] font-semibold text-slate-500 uppercase tracking-wider border-b border-slate-200">
                    <th className="py-2.5 px-3">Field Name</th>
                    <th className="py-2.5 px-3">Extracted Value</th>
                    <th className="py-2.5 px-3">Confidence</th>
                    <th className="py-2.5 px-3">Source Page</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {documents.flatMap(d => d.extracted_fields || []).length === 0 ? (
                    <tr>
                      <td colSpan={4} className="py-6 text-center text-slate-400">
                        No structured fields extracted yet. Run the AI Investigation pipeline to extract entities.
                      </td>
                    </tr>
                  ) : (
                    documents.flatMap(d => d.extracted_fields || []).map((f) => (
                      <tr key={f.id} className="hover:bg-slate-50/60">
                        <td className="py-2.5 px-3 font-semibold text-slate-700 capitalize">
                          {f.field_name.replace(/_/g, ' ')}
                        </td>
                        <td className="py-2.5 px-3 font-mono text-slate-900 font-medium">
                          {f.field_value || 'null'}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded font-semibold text-[11px]">
                            {(f.confidence * 100).toFixed(0)}%
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-500">
                          Page {f.source_page}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
