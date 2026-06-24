"use client";

import { useState, useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { candidatesApi, jobsApi } from "@/lib/api";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { cn } from "@/lib/utils";
import { Upload, X, FileText, CheckCircle, AlertCircle } from "lucide-react";

interface Props {
  onClose: () => void;
  onSuccess: () => void;
}

export function ResumeUploadModal({ onClose, onSuccess }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ success: boolean; data?: Record<string, unknown>; error?: string } | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles[0]) setFile(acceptedFiles[0]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      "application/pdf": [".pdf"],
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document": [".docx"],
      "text/plain": [".txt"],
    },
    maxFiles: 1,
  });

  async function handleUpload() {
    if (!file || !firstName || !lastName || !email) return;
    setLoading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("first_name", firstName);
      formData.append("last_name", lastName);
      formData.append("email", email);
      if (phone) formData.append("phone", phone);

      const res = await candidatesApi.uploadResume(formData);
      setResult({ success: true, data: res.data });
      onSuccess();
    } catch (err: unknown) {
      const message = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail || "Upload failed";
      setResult({ success: false, error: message });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-xl w-full max-w-lg">
        <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Upload Resume</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 space-y-4">
          {result ? (
            <div className="text-center py-6">
              {result.success ? (
                <>
                  <CheckCircle className="w-12 h-12 text-green-500 mx-auto mb-3" />
                  <h3 className="font-semibold text-gray-900 mb-1">Resume Uploaded!</h3>
                  <p className="text-sm text-gray-500 mb-2">AI is processing the resume...</p>
                  {(result.data as { is_reapplicant?: boolean })?.is_reapplicant && (
                    <div className="mt-3 p-3 bg-purple-50 border border-purple-200 rounded-lg text-sm text-purple-700">
                      Reapplicant detected — intelligence report generated
                    </div>
                  )}
                  {(result.data as { department?: string })?.department && (
                    <p className="text-sm text-gray-600">Department: <strong>{(result.data as { department: string }).department}</strong></p>
                  )}
                  <Button className="mt-4" onClick={onClose}>Done</Button>
                </>
              ) : (
                <>
                  <AlertCircle className="w-12 h-12 text-red-500 mx-auto mb-3" />
                  <h3 className="font-semibold text-gray-900 mb-1">Upload Failed</h3>
                  <p className="text-sm text-red-600">{result.error}</p>
                  <Button className="mt-4" variant="outline" onClick={() => setResult(null)}>Try Again</Button>
                </>
              )}
            </div>
          ) : (
            <>
              {/* Dropzone */}
              <div
                {...getRootProps()}
                className={cn(
                  "border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors",
                  isDragActive ? "border-brand-500 bg-brand-50" : "border-gray-300 hover:border-brand-400 hover:bg-gray-50",
                  file && "border-green-400 bg-green-50"
                )}
              >
                <input {...getInputProps()} />
                {file ? (
                  <>
                    <FileText className="w-8 h-8 text-green-600 mx-auto mb-2" />
                    <p className="text-sm font-medium text-green-700">{file.name}</p>
                    <p className="text-xs text-green-600">{(file.size / 1024).toFixed(0)} KB</p>
                  </>
                ) : (
                  <>
                    <Upload className="w-8 h-8 text-gray-400 mx-auto mb-2" />
                    <p className="text-sm text-gray-600">Drop a resume here or click to select</p>
                    <p className="text-xs text-gray-400 mt-1">PDF, DOCX, or TXT — max 10MB</p>
                  </>
                )}
              </div>

              {/* Candidate info */}
              <div className="grid grid-cols-2 gap-3">
                <Input label="First Name" placeholder="Jane" value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
                <Input label="Last Name" placeholder="Smith" value={lastName} onChange={(e) => setLastName(e.target.value)} required />
              </div>
              <Input label="Email" type="email" placeholder="jane@example.com" value={email} onChange={(e) => setEmail(e.target.value)} required />
              <Input label="Phone (optional)" placeholder="+1 555 000 0000" value={phone} onChange={(e) => setPhone(e.target.value)} />

              <div className="flex gap-3 pt-2">
                <Button variant="outline" className="flex-1" onClick={onClose}>Cancel</Button>
                <Button
                  className="flex-1"
                  loading={loading}
                  disabled={!file || !firstName || !lastName || !email}
                  onClick={handleUpload}
                >
                  Upload & Parse
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
