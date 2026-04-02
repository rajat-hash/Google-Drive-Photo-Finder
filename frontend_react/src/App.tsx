
import { useState } from 'react';
import { DriveConnect } from '@/components/DriveConnect';
import { SearchUploader } from '@/components/SearchUploader';
import { PhotoGrid } from '@/components/PhotoGrid';
import { LayoutGrid } from 'lucide-react';

interface MatchingPhotos {
  person_id: string;
  count: number;
  photos: any[];
}

function App() {
  const [driveUrl, setDriveUrl] = useState<string>('');
  const [searchResults, setSearchResults] = useState<MatchingPhotos | null>(null);

  const handleDriveConnect = (url: string) => {
    setDriveUrl(url);
    // Reset search results when changing drive (though usually they won't change drive often)
    setSearchResults(null);
  };

  return (
    <div className="min-h-screen bg-gray-50 font-sans text-gray-900">
      {/* Header */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-600 rounded-lg text-white">
              <LayoutGrid className="w-6 h-6" />
            </div>
            <h1 className="text-xl font-bold tracking-tight text-gray-900">
              Drive Photo Finder
            </h1>
          </div>
          <div className="flex items-center gap-4">
            {/* Placeholder for user profile or other actions */}
            <div className="text-sm text-gray-500">v1.0</div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">

          <div className="text-center mb-10">
            <h2 className="text-3xl font-bold text-gray-900 mb-3">Find Faces in Google Drive</h2>
            <p className="text-lg text-gray-600 max-w-2xl mx-auto">
              Connect a public Google Drive folder and upload a photo to find all matching pictures instantly.
            </p>
          </div>

          <DriveConnect
            onConnect={handleDriveConnect}
            isConnected={!!driveUrl}
          />

          <SearchUploader
            driveUrl={driveUrl}
            onSearchResults={setSearchResults}
          />

          {searchResults && (
            <div id="results" className="animate-in fade-in slide-in-from-bottom-10 duration-500">
              <PhotoGrid
                personId={searchResults.person_id}
                count={searchResults.count}
                photos={searchResults.photos}
              />
            </div>
          )}

        </div>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-200 py-8 mt-auto">
        <div className="max-w-7xl mx-auto px-6 text-center text-sm text-gray-500">
          <p>© 2026 Drive Photo Finder. Built with React & FastAPI.</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
