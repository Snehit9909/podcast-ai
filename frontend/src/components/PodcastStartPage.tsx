import React, { useState, useEffect } from 'react';

interface PodcastStartPageProps {
  onStart: (topic: string) => void;
}

const PodcastStartPage: React.FC<PodcastStartPageProps> = ({ onStart }) => {
  const [topic, setTopic] = useState('AWS Serverless Architecture Best Practices');
  const [isFocused, setIsFocused] = useState(false);
  const [mousePosition, setMousePosition] = useState({ x: 0, y: 0 });

  useEffect(() => {
    const handleMouseMove = (e: MouseEvent) => {
      setMousePosition({ x: e.clientX, y: e.clientY });
    };
    window.addEventListener('mousemove', handleMouseMove);
    return () => window.removeEventListener('mousemove', handleMouseMove);
  }, []);

  const handleStart = () => {
    if (topic.trim()) {
      onStart(topic);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-cyan-50 to-blue-100 flex flex-col relative overflow-hidden">
      {/* Mouse-following gradient orb */}
      <div 
        className="absolute w-96 h-96 rounded-full blur-3xl opacity-15 pointer-events-none transition-all duration-700 ease-out"
        style={{
          background: 'radial-gradient(circle, rgba(59, 130, 246, 0.6) 0%, rgba(6, 182, 212, 0.3) 100%)',
          left: `${mousePosition.x - 192}px`,
          top: `${mousePosition.y - 192}px`,
        }}
      ></div>

      {/* Subtle floating background elements */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-20 left-20 w-32 h-32 bg-blue-300 rounded-full opacity-10 blur-2xl" style={{ animation: 'float 8s ease-in-out infinite' }}></div>
        <div className="absolute bottom-20 right-20 w-40 h-40 bg-cyan-300 rounded-full opacity-10 blur-2xl" style={{ animation: 'float 10s ease-in-out infinite 2s' }}></div>
      </div>

      {/* Header */}
      <div className="pt-16 pb-8 text-center relative z-10">
        <h1 className="text-5xl font-bold text-gray-800 mb-3 tracking-tight">
          Podcast AI Orchestrator
        </h1>
        <div className="w-24 h-1 bg-gradient-to-r from-blue-500 to-cyan-500 mx-auto rounded-full mb-4"></div>
        <p className="text-gray-600 text-lg">AI-Powered Intelligent Conversations</p>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col items-center justify-center px-8 pb-20 relative z-10">
        {/* Avatar */}
        <div className="relative mb-12">
          {/* Subtle glow layers */}
          <div 
            className="absolute inset-0 rounded-full bg-gradient-to-r from-blue-400 to-cyan-400 blur-3xl opacity-20"
            style={{ 
              width: '260px', 
              height: '260px', 
              top: '-30px', 
              left: '-30px',
              animation: 'breathe 4s ease-in-out infinite'
            }}
          ></div>
          <div 
            className="absolute inset-0 rounded-full bg-gradient-to-r from-cyan-400 to-blue-500 blur-2xl opacity-15"
            style={{ 
              width: '220px', 
              height: '220px', 
              top: '-10px', 
              left: '-10px',
              animation: 'breathe 4s ease-in-out infinite 0.5s'
            }}
          ></div>
          
          {/* Main circle */}
          <div className="relative w-48 h-48 rounded-full bg-gradient-to-br from-blue-500 to-cyan-500 shadow-2xl flex items-center justify-center hover:scale-105 transition-transform duration-300">
            <div className="w-40 h-40 rounded-full bg-gray-800 flex items-center justify-center">
              {/* Waveform */}
              <div className="flex items-center gap-1.5">
                {[6, 12, 18, 24, 18, 12, 6].map((height, i) => (
                  <div
                    key={i}
                    className="w-1.5 bg-white rounded-full shadow-lg"
                    style={{ 
                      height: `${height}px`,
                      animation: `wave 1.5s ease-in-out infinite ${i * 0.1}s`,
                      boxShadow: '0 0 8px rgba(255, 255, 255, 0.5)'
                    }}
                  ></div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Description */}
        <div className="text-center max-w-xl mb-10">
          <p className="text-gray-700 text-lg mb-2">
            Create engaging podcast conversations with AI
          </p>
          <p className="text-gray-500 text-sm">
            Multiple expert personas • Real-time orchestration • Natural dialogue
          </p>
        </div>

        {/* Input Section */}
        <div className="w-full max-w-2xl space-y-6">
          <div>
            <label className="block text-sm font-semibold text-gray-700 mb-3 text-center">
              What topic would you like to explore?
            </label>
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              placeholder="Enter your podcast topic..."
              className={`w-full px-6 py-4 rounded-xl border-2 bg-white text-gray-800 text-center focus:outline-none transition-all shadow-md text-base ${
                isFocused ? 'border-blue-500 shadow-lg scale-105' : 'border-gray-200'
              }`}
              onKeyPress={(e) => e.key === 'Enter' && handleStart()}
            />
          </div>

          {/* Start Button */}
          <button
            onClick={handleStart}
            className="w-full px-8 py-4 bg-gradient-to-r from-blue-600 to-cyan-600 text-white rounded-xl font-semibold shadow-lg hover:shadow-xl hover:from-blue-700 hover:to-cyan-700 hover:scale-105 transition-all duration-200 text-lg"
          >
            Start Recording
          </button>
        </div>
      </div>

      {/* Footer Features */}
      <div className="pb-12 flex justify-center gap-12 relative z-10">
        <div className="flex flex-col items-center group cursor-default">
          <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center mb-2 group-hover:scale-110 transition-transform">
            <span className="text-2xl">🎙️</span>
          </div>
          <p className="text-xs font-medium text-gray-700">Real-time</p>
        </div>
        <div className="flex flex-col items-center group cursor-default">
          <div className="w-12 h-12 rounded-xl bg-cyan-100 flex items-center justify-center mb-2 group-hover:scale-110 transition-transform">
            <span className="text-2xl">🤖</span>
          </div>
          <p className="text-xs font-medium text-gray-700">AI-Powered</p>
        </div>
        <div className="flex flex-col items-center group cursor-default">
          <div className="w-12 h-12 rounded-xl bg-blue-100 flex items-center justify-center mb-2 group-hover:scale-110 transition-transform">
            <span className="text-2xl">✨</span>
          </div>
          <p className="text-xs font-medium text-gray-700">Natural Flow</p>
        </div>
      </div>
    </div>
  );
};

export default PodcastStartPage;
