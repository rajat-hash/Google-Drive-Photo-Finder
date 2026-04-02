
import { ExternalLink, Image as ImageIcon } from 'lucide-react';

interface Photo {
    photo_id: string;
    thumbnail_url: string;
    folder_id: string;
}

interface PhotoGridProps {
    personId: string | null;
    count: number;
    photos: Photo[];
}

export function PhotoGrid({ personId, count, photos }: PhotoGridProps) {
    if (!personId) return null;

    return (
        <div className="w-full max-w-6xl mx-auto px-6 pb-20">
            <div className="flex items-center justify-between mb-6">
                <h3 className="text-xl font-semibold text-gray-900 flex items-center gap-2">
                    Found {count} Matches
                    <span className="text-sm font-normal text-gray-500 bg-gray-100 px-2 py-1 rounded-full">
                        {personId}
                    </span>
                </h3>
            </div>

            {photos.length === 0 ? (
                <div className="text-center py-20 bg-gray-50 rounded-xl border border-dashed border-gray-300">
                    <ImageIcon className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                    <p className="text-gray-500">No photos found for this person.</p>
                </div>
            ) : (
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6">
                    {photos.map((photo) => (
                        <div
                            key={photo.photo_id}
                            className="group relative aspect-square bg-gray-100 rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-all border border-gray-100"
                        >
                            <img
                                src={photo.thumbnail_url}
                                alt={photo.photo_id}
                                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110"
                                loading="lazy"
                                referrerPolicy="no-referrer"
                                onError={(e) => {
                                    (e.target as HTMLImageElement).src = 'https://via.placeholder.com/300?text=Error';
                                }}
                            />

                            <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity flex flex-col justify-end p-4">
                                <a
                                    href={`https://drive.google.com/open?id=${photo.photo_id}`}
                                    target="_blank"
                                    rel="noreferrer"
                                    className="flex items-center justify-center gap-2 w-full py-2 bg-white/90 backdrop-blur-sm hover:bg-white text-gray-900 text-sm font-medium rounded-lg transition-colors"
                                >
                                    <ExternalLink className="w-4 h-4" />
                                    Open in Drive
                                </a>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}
