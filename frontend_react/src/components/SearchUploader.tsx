
import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, Search, Loader2 } from 'lucide-react';
import axios from 'axios';
import { cn } from '@/lib/utils';
import heic2any from 'heic2any';

interface SearchUploaderProps {
    driveUrl: string;
    onSearchResults: (results: any) => void;
}

export function SearchUploader({ driveUrl, onSearchResults }: SearchUploaderProps) {
    const [isSearching, setIsSearching] = useState(false);
    const [error, setError] = useState('');
    const [preview, setPreview] = useState<string | null>(null);

    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        const file = acceptedFiles[0];
        if (!file) return;

        // 1. Immediate UI Feedback
        setIsSearching(true);
        setError('');

        // Optimistic preview for non-HEIC, or placeholder/loading for HEIC
        if (!(file.type === 'image/heic' || file.name.toLowerCase().endsWith('.heic'))) {
            setPreview(URL.createObjectURL(file));
        } else {
            // For HEIC, we might want to show a spinner or a placeholder while converting
            // The main 'Scanning faces...' spinner will cover this anyway
            setPreview(null);
        }

        try {
            // 2. Async Pre-processing (HEIC Conversion)
            let previewUrl = URL.createObjectURL(file);

            if (file.type === 'image/heic' || file.name.toLowerCase().endsWith('.heic')) {
                try {
                    const convertedBlob = await heic2any({
                        blob: file,
                        toType: "image/jpeg",
                    });
                    const blobToUse = Array.isArray(convertedBlob) ? convertedBlob[0] : convertedBlob;
                    previewUrl = URL.createObjectURL(blobToUse);
                    // Update preview once ready
                    setPreview(previewUrl);
                } catch (e) {
                    console.error("HEIC preview conversion failed", e);
                }
            }

            // 3. Upload & Search
            const formData = new FormData();
            formData.append('image', file);
            formData.append('drive_url', driveUrl);

            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5001';
            const response = await axios.post(`${API_URL}/search`, formData, {
                headers: {
                    'Content-Type': 'multipart/form-data',
                },
            });

            console.log("Search results:", response.data);
            onSearchResults(response.data);
            setIsSearching(false); // Stop scanning only on success/finish

        } catch (err: any) {
            console.error(err);
            setError(err.response?.data?.detail?.message || err.response?.data?.detail || 'Search failed');
            onSearchResults(null);
            setIsSearching(false);
        }
    }, [driveUrl, onSearchResults]);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: {
            'image/*': ['.jpeg', '.jpg', '.png', '.heic']
        },
        maxFiles: 1,
        disabled: !driveUrl || isSearching
    });

    return (
        <div className="w-full max-w-2xl mx-auto mb-12">
            <div
                {...getRootProps()}
                className={cn(
                    "relative overflow-hidden rounded-xl border-2 border-dashed transition-all cursor-pointer h-64 flex flex-col items-center justify-center text-center p-8",
                    isDragActive ? "border-blue-500 bg-blue-50" : "border-gray-300 hover:border-gray-400 bg-gray-50",
                    !driveUrl && "opacity-50 cursor-not-allowed"
                )}
            >
                <input {...getInputProps()} />

                {isSearching ? (
                    <div className="flex flex-col items-center gap-3 z-10">
                        <div className="relative">
                            <div className="w-16 h-16 rounded-full bg-white p-1 shadow-md">
                                {preview && <img src={preview} alt="Scanning" className="w-full h-full rounded-full object-cover opacity-50" />}
                            </div>
                            <div className="absolute inset-0 flex items-center justify-center">
                                <Loader2 className="w-8 h-8 text-blue-600 animate-spin" />
                            </div>
                        </div>
                        <p className="font-medium text-gray-900">Scanning faces...</p>
                    </div>
                ) : preview && !isDragActive ? (
                    <div className="flex flex-col items-center gap-3 z-10 w-full h-full">
                        <img src={preview} alt="Reference" className="h-full object-contain rounded-lg shadow-sm" />
                        <div className="absolute inset-0 bg-black/40 flex items-center justify-center opacity-0 hover:opacity-100 transition-opacity">
                            <p className="text-white font-medium flex items-center gap-2">
                                <Upload className="w-5 h-5" />
                                Drop new photo to search
                            </p>
                        </div>
                    </div>
                ) : (
                    <div className="flex flex-col items-center gap-3 text-gray-500">
                        <div className="w-16 h-16 rounded-full bg-blue-100 flex items-center justify-center text-blue-600 mb-2">
                            <Search className="w-8 h-8" />
                        </div>
                        <p className="font-medium text-lg text-gray-700">
                            {driveUrl ? "Drop a photo here to search" : "Connect drive to start searching"}
                        </p>
                        <p className="text-sm">or click to upload</p>
                    </div>
                )}
            </div>

            {error && (
                <div className="mt-4 p-4 bg-red-50 text-red-600 rounded-lg text-center font-medium border border-red-100">
                    {error}
                </div>
            )}
        </div>
    );
}
