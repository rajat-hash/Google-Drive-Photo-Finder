
import React, { useState } from 'react';
import { Cloud, Loader2, CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import axios from 'axios';

interface DriveConnectProps {
    onConnect: (driveUrl: string) => void;
    isConnected: boolean;
}

export function DriveConnect({ onConnect, isConnected }: DriveConnectProps) {
    const [driveUrl, setDriveUrl] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState('');

    const handleConnect = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!driveUrl) return;

        setIsLoading(true);
        setError('');

        try {
            // Hit backend to index
            const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5001';
            await axios.post(`${API_URL}/index`, { drive_url: driveUrl });

            onConnect(driveUrl);
        } catch (err: any) {
            setError(err.response?.data?.detail || 'Failed to connect to drive');
            setIsLoading(false); // Only stop loading on error, keep "Connected" state managed by parent or success
        } finally {
            if (!isConnected) { // If unconnected (i.e. error), stop loading. Success is handled by prop update usually, but let's be safe.
                // Actually parent updates `isConnected` prop.
                // We will rely on `isConnected` to hide the spinner.
                setIsLoading(false);
            }
        }
    };

    return (
        <div className="w-full max-w-2xl mx-auto p-6 bg-white rounded-xl shadow-sm border border-gray-100 mb-8">
            <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-blue-50 rounded-lg">
                    <Cloud className="w-6 h-6 text-blue-600" />
                </div>
                <div>
                    <h2 className="text-lg font-semibold text-gray-900">Connect Google Drive</h2>
                    <p className="text-sm text-gray-500">Enter the public folder link to start searching</p>
                </div>
            </div>

            <form onSubmit={handleConnect} className="flex gap-3">
                <div className="flex-1">
                    <input
                        type="url"
                        value={driveUrl}
                        onChange={(e) => setDriveUrl(e.target.value)}
                        placeholder="https://drive.google.com/drive/folders/..."
                        className="w-full px-4 py-3 rounded-lg border border-gray-200 focus:border-blue-500 focus:ring-2 focus:ring-blue-100 outline-none transition-all"
                        disabled={isConnected || isLoading}
                    />
                </div>
                <button
                    type="submit"
                    disabled={isConnected || isLoading || !driveUrl}
                    className={cn(
                        "px-6 py-3 rounded-lg font-medium transition-all flex items-center gap-2",
                        isConnected
                            ? "bg-green-50 text-green-700 border border-green-200"
                            : "bg-blue-600 text-white hover:bg-blue-700 shadow-md hover:shadow-lg disabled:opacity-50 disabled:shadow-none"
                    )}
                >
                    {isLoading ? (
                        <>
                            <Loader2 className="w-4 h-4 animate-spin" />
                            Indexing...
                        </>
                    ) : isConnected ? (
                        <>
                            <CheckCircle2 className="w-4 h-4" />
                            Connected
                        </>
                    ) : (
                        "Connect"
                    )}
                </button>
            </form>

            {error && (
                <div className="mt-3 text-sm text-red-600 bg-red-50 p-3 rounded-lg border border-red-100">
                    {error}
                </div>
            )}
        </div>
    );
}
