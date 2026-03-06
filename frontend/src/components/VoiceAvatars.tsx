import React from 'react';

interface Speaker {
  name: string;
  role: string;
  isActive?: boolean;
}

interface VoiceAvatarsProps {
  speakers: Speaker[];
  activeSpeaker?: string;
}

const VoiceAvatars: React.FC<VoiceAvatarsProps> = ({ speakers, activeSpeaker }) => {
  return (
    <div className="flex flex-col gap-8 py-8 px-4 bg-gray-900 min-h-screen">
      {speakers.map((speaker, idx) => {
        const isActive = activeSpeaker === speaker.name;
        
        return (
          <div key={idx} className="relative flex items-center justify-center">
            {/* Outer glow rings */}
            <div 
              className={`absolute inset-0 rounded-full blur-2xl transition-opacity duration-500 ${
                isActive ? 'opacity-40 animate-pulse' : 'opacity-20'
              }`}
              style={{ 
                width: '140px', 
                height: '140px', 
                top: '-20px', 
                left: '-20px',
                background: 'radial-gradient(circle, #3b82f6 0%, #06b6d4 100%)'
              }}
            ></div>
            
            {/* Main avatar circle */}
            <div 
              className={`relative w-24 h-24 rounded-full bg-gradient-to-br from-blue-400 to-cyan-500 shadow-2xl flex items-center justify-center transition-all duration-300 ${
                isActive ? 'scale-110' : 'scale-100'
              }`}
            >
              <div className="w-20 h-20 rounded-full bg-gray-800 flex items-center justify-center">
                {/* Audio Waveform */}
                <div className="flex items-center gap-0.5">
                  {[3, 6, 9, 12, 9, 6, 3].map((height, i) => (
                    <div
                      key={i}
                      className={`w-0.5 bg-white rounded-full transition-all ${
                        isActive ? 'animate-pulse' : 'opacity-50'
                      }`}
                      style={{ 
                        height: `${height * (isActive ? 1.5 : 1)}px`,
                        animationDelay: `${i * 0.1}s`,
                        animationDuration: '0.8s'
                      }}
                    ></div>
                  ))}
                </div>
              </div>
            </div>

            {/* Speaker label (optional, can be shown on hover) */}
            {isActive && (
              <div className="absolute -right-24 bg-blue-500/90 backdrop-blur-sm px-3 py-1 rounded-lg text-white text-xs font-medium whitespace-nowrap animate-fadeIn">
                {speaker.name}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

export default VoiceAvatars;
