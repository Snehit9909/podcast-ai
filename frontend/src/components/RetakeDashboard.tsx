import React, { useState } from 'react';

interface Section {
  id: string;
  title: string;
  status: 'completed' | 'in_progress' | 'pending';
  messages: any[];
  timestamp?: string;
}

interface RetakeDashboardProps {
  sections: Section[];
  currentSectionId: string | null;
  onRetakeSection: (sectionId: string) => void;
  onContinue: () => void;
  conversationContext: any[];
}

const RetakeDashboard: React.FC<RetakeDashboardProps> = ({
  sections,
  currentSectionId,
  onRetakeSection,
  onContinue,
  conversationContext
}) => {
  const [selectedSection, setSelectedSection] = useState<string | null>(null);
  const [showContextPreview, setShowContextPreview] = useState(false);

  const handleRetake = (sectionId: string) => {
    if (window.confirm('Are you sure you want to retake this section? The current progress will be saved as context.')) {
      onRetakeSection(sectionId);
    }
  };

  const getSectionMessages = (sectionId: string) => {
    const section = sections.find(s => s.id === sectionId);
    return section?.messages || [];
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-cyan-50 to-blue-100 p-8">
      {/* Header */}
      <div className="max-w-6xl mx-auto mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-gray-800 mb-2">Retake Dashboard</h1>
            <p className="text-gray-600">Review and retake sections while preserving conversation context</p>
          </div>
          <button
            onClick={onContinue}
            className="px-6 py-3 bg-gradient-to-r from-green-500 to-emerald-500 text-white rounded-xl font-semibold shadow-lg hover:scale-105 transition-all"
          >
            Continue Recording
          </button>
        </div>
      </div>

      {/* Context Preview Toggle */}
      <div className="max-w-6xl mx-auto mb-6">
        <button
          onClick={() => setShowContextPreview(!showContextPreview)}
          className="px-4 py-2 bg-white/70 backdrop-blur-sm border border-blue-200 rounded-lg text-sm font-medium text-gray-700 hover:bg-white transition-all"
        >
          {showContextPreview ? '🔽 Hide' : '▶️ Show'} Conversation Context ({conversationContext.length} messages)
        </button>
        
        {showContextPreview && (
          <div className="mt-4 p-4 bg-white/70 backdrop-blur-sm rounded-xl border border-blue-200 max-h-64 overflow-y-auto">
            <h3 className="font-semibold text-gray-700 mb-3">Full Conversation Context</h3>
            <div className="space-y-2">
              {conversationContext.map((msg, idx) => (
                <div key={idx} className="text-sm p-2 bg-blue-50 rounded">
                  <span className="font-medium text-blue-700">{msg.speaker_name || 'AI'}:</span>
                  <span className="text-gray-700 ml-2">{msg.text || msg.question || msg.response || ''}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Sections Grid */}
      <div className="max-w-6xl mx-auto grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {sections.map((section, idx) => {
          const isCompleted = section.status === 'completed';
          const isCurrent = section.id === currentSectionId;
          const messageCount = section.messages?.length || 0;

          return (
            <div
              key={section.id}
              className={`relative p-6 rounded-2xl border-2 transition-all cursor-pointer ${
                isCurrent
                  ? 'bg-blue-100/70 border-blue-400 shadow-lg'
                  : isCompleted
                  ? 'bg-white/70 border-green-300 hover:shadow-lg'
                  : 'bg-white/50 border-gray-300 opacity-60'
              } backdrop-blur-sm`}
              onClick={() => setSelectedSection(section.id)}
            >
              {/* Status Badge */}
              <div className="absolute top-4 right-4">
                {isCompleted && (
                  <span className="px-3 py-1 bg-green-500 text-white text-xs font-semibold rounded-full">
                    ✓ Completed
                  </span>
                )}
                {isCurrent && (
                  <span className="px-3 py-1 bg-blue-500 text-white text-xs font-semibold rounded-full animate-pulse">
                    ● Recording
                  </span>
                )}
                {section.status === 'pending' && (
                  <span className="px-3 py-1 bg-gray-400 text-white text-xs font-semibold rounded-full">
                    Pending
                  </span>
                )}
              </div>

              {/* Section Number */}
              <div className="text-4xl font-bold text-blue-500 mb-2">
                {idx + 1}
              </div>

              {/* Section Title */}
              <h3 className="text-lg font-semibold text-gray-800 mb-3 pr-20">
                {section.title}
              </h3>

              {/* Message Count */}
              <div className="text-sm text-gray-600 mb-4">
                {messageCount} message{messageCount !== 1 ? 's' : ''} recorded
              </div>

              {/* Timestamp */}
              {section.timestamp && (
                <div className="text-xs text-gray-500 mb-4">
                  {new Date(section.timestamp).toLocaleString()}
                </div>
              )}

              {/* Action Buttons */}
              {isCompleted && (
                <div className="flex gap-2">
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleRetake(section.id);
                    }}
                    className="flex-1 px-4 py-2 bg-orange-500 text-white rounded-lg font-medium hover:bg-orange-600 transition-all text-sm"
                  >
                    🔄 Retake
                  </button>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedSection(section.id);
                    }}
                    className="px-4 py-2 bg-blue-500 text-white rounded-lg font-medium hover:bg-blue-600 transition-all text-sm"
                  >
                    👁️
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Section Detail Modal */}
      {selectedSection && (
        <div
          className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-8"
          onClick={() => setSelectedSection(null)}
        >
          <div
            className="bg-white rounded-2xl shadow-2xl max-w-3xl w-full max-h-[80vh] overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="p-6 border-b border-gray-200 flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold text-gray-800">
                  {sections.find(s => s.id === selectedSection)?.title}
                </h2>
                <p className="text-sm text-gray-500 mt-1">Section Preview</p>
              </div>
              <button
                onClick={() => setSelectedSection(null)}
                className="text-gray-400 hover:text-gray-600 text-2xl"
              >
                ×
              </button>
            </div>

            {/* Modal Content */}
            <div className="p-6 overflow-y-auto max-h-[60vh]">
              <div className="space-y-4">
                {getSectionMessages(selectedSection).map((msg, idx) => {
                  const isAI = msg.type?.startsWith('orchestrator_') || msg.speaker_name === 'AI';
                  return (
                    <div key={idx} className={`flex ${isAI ? 'justify-start' : 'justify-end'}`}>
                      <div className={`max-w-[70%] ${isAI ? 'mr-auto' : 'ml-auto'}`}>
                        <div className="text-xs font-semibold text-gray-600 mb-1">
                          {msg.speaker_name || 'AI'}
                        </div>
                        <div className={`p-3 rounded-lg ${
                          isAI ? 'bg-blue-100' : 'bg-gray-100'
                        }`}>
                          <p className="text-sm text-gray-800">
                            {msg.text || msg.question || msg.response || ''}
                          </p>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Modal Footer */}
            <div className="p-6 border-t border-gray-200 flex gap-3">
              <button
                onClick={() => {
                  handleRetake(selectedSection);
                  setSelectedSection(null);
                }}
                className="flex-1 px-6 py-3 bg-orange-500 text-white rounded-xl font-semibold hover:bg-orange-600 transition-all"
              >
                🔄 Retake This Section
              </button>
              <button
                onClick={() => setSelectedSection(null)}
                className="px-6 py-3 bg-gray-200 text-gray-700 rounded-xl font-semibold hover:bg-gray-300 transition-all"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default RetakeDashboard;
