import React from 'react';

interface PodcastIntroPageProps {
  introText?: string;
}

const PodcastIntroPage: React.FC<PodcastIntroPageProps> = ({ introText }) => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-cyan-50 to-blue-100 flex flex-col items-center justify-center p-8">
      {/* Animated Avatar with Waveform */}
      <div className="relative mb-12">
        {/* Outer glow rings */}
        <div className="absolute inset-0 rounded-full bg-blue-400 opacity-30 blur-3xl animate-pulse" 
             style={{ width: '280px', height: '280px', top: '-40px', left: '-40px' }}></div>
        <div className="absolute inset-0 rounded-full bg-cyan-400 opacity-20 blur-2xl animate-pulse" 
             style={{ width: '240px', height: '240px', top: '-20px', left: '-20px', animationDelay: '0.5s' }}></div>
        
        {/* Main circle */}
        <div className="relative w-48 h-48 rounded-full bg-gradient-to-br from-blue-400 to-cyan-500 shadow-2xl flex items-center justify-center">
          <div className="w-40 h-40 rounded-full bg-gray-800 flex items-center justify-center">
            {/* Audio Waveform */}
            <div className="flex items-center gap-1">
              {[4, 8, 12, 16, 12, 8, 4].map((height, i) => (
                <div
                  key={i}
                  className="w-1 bg-white rounded-full animate-pulse"
                  style={{ 
                    height: `${height * 2}px`,
                    animationDelay: `${i * 0.1}s`,
                    animationDuration: '0.8s'
                  }}
                ></div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Intro Text Box */}
      <div className="w-full max-w-md px-8 py-6 bg-blue-100/50 backdrop-blur-sm rounded-2xl border border-blue-200/50 shadow-lg">
        <p className="text-gray-700 text-center leading-relaxed">
          {introText || 'Preparing your podcast experience...'}
        </p>
      </div>
    </div>
  );
};

export default PodcastIntroPage;
