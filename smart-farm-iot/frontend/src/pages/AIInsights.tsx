import React, { useState } from 'react';
import { useMutation, useQuery } from 'react-query';
import { Send, Brain, MessageCircle, Lightbulb, TrendingUp, AlertCircle } from 'lucide-react';
import { toast } from 'react-hot-toast';
import apiService from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

interface ChatMessage {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

const AIInsights: React.FC = () => {
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [inputMessage, setInputMessage] = useState('');
  const [selectedZone, setSelectedZone] = useState<string>('');
  const [insightQuery, setInsightQuery] = useState('');

  const { data: zones } = useQuery('zones', apiService.getZones);

  const chatMutation = useMutation(apiService.chatWithLLM, {
    onSuccess: (data) => {
      setChatMessages(prev => [...prev, {
        id: Date.now().toString(),
        type: 'assistant',
        content: data.response,
        timestamp: new Date()
      }]);
    },
    onError: () => {
      toast.error('Failed to get AI response');
    }
  });

  const insightsMutation = useMutation(apiService.getLLMInsights, {
    onSuccess: (data) => {
      setChatMessages(prev => [...prev, {
        id: Date.now().toString(),
        type: 'assistant',
        content: data.insights,
        timestamp: new Date()
      }]);
    },
    onError: () => {
      toast.error('Failed to generate insights');
    }
  });

  const handleSendMessage = () => {
    if (!inputMessage.trim()) return;

    // Add user message
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      type: 'user',
      content: inputMessage,
      timestamp: new Date()
    };

    setChatMessages(prev => [...prev, userMessage]);
    
    // Send to AI
    chatMutation.mutate(inputMessage);
    setInputMessage('');
  };

  const handleGenerateInsights = () => {
    if (!insightQuery.trim()) {
      toast.error('Please enter a query for insights');
      return;
    }

    // Add user query as message
    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      type: 'user',
      content: insightQuery,
      timestamp: new Date()
    };

    setChatMessages(prev => [...prev, userMessage]);

    // Generate insights
    insightsMutation.mutate({
      query: insightQuery,
      zone_id: selectedZone || undefined,
      include_recommendations: true
    });

    setInsightQuery('');
  };

  const predefinedQueries = [
    {
      icon: <TrendingUp className="h-5 w-5" />,
      title: "Overall Farm Status",
      query: "What's the current overall status of my farm? Any areas that need attention?"
    },
    {
      icon: <AlertCircle className="h-5 w-5" />,
      title: "Alert Analysis",
      query: "Analyze current alerts and provide recommendations for addressing them."
    },
    {
      icon: <Lightbulb className="h-5 w-5" />,
      title: "Optimization Tips",
      query: "What optimizations can I make to improve crop yield and reduce resource usage?"
    },
    {
      icon: <Brain className="h-5 w-5" />,
      title: "Predictive Analysis",
      query: "Based on current trends, what should I expect in the next few days?"
    }
  ];

  const handlePredefinedQuery = (query: string) => {
    setInsightQuery(query);
    handleGenerateInsights();
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">AI Farm Insights</h1>
        <p className="mt-1 text-sm text-gray-500">
          Get AI-powered insights and recommendations for your farm management
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Insights Panel */}
        <div className="lg:col-span-1 space-y-6">
          {/* Zone Selection */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Focus Zone</h3>
            <select
              value={selectedZone}
              onChange={(e) => setSelectedZone(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
            >
              <option value="">All Zones</option>
              {zones?.map((zone) => (
                <option key={zone.id} value={zone.id}>
                  {zone.name}
                </option>
              ))}
            </select>
          </div>

          {/* Quick Insights */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Insights</h3>
            <div className="space-y-3">
              {predefinedQueries.map((item, index) => (
                <button
                  key={index}
                  onClick={() => handlePredefinedQuery(item.query)}
                  className="w-full text-left p-3 rounded-lg border border-gray-200 hover:border-green-300 hover:bg-green-50 transition-colors"
                  disabled={insightsMutation.isLoading}
                >
                  <div className="flex items-center space-x-3">
                    <div className="text-green-600">{item.icon}</div>
                    <div>
                      <p className="font-medium text-gray-900">{item.title}</p>
                      <p className="text-sm text-gray-500 mt-1">{item.query}</p>
                    </div>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Custom Query */}
          <div className="bg-white shadow rounded-lg p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Custom Query</h3>
            <textarea
              value={insightQuery}
              onChange={(e) => setInsightQuery(e.target.value)}
              placeholder="Ask about specific aspects of your farm..."
              rows={4}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
            />
            <button
              onClick={handleGenerateInsights}
              disabled={insightsMutation.isLoading || !insightQuery.trim()}
              className="mt-3 w-full flex items-center justify-center px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {insightsMutation.isLoading ? (
                <LoadingSpinner size="sm" />
              ) : (
                <>
                  <Brain className="h-4 w-4 mr-2" />
                  Generate Insights
                </>
              )}
            </button>
          </div>
        </div>

        {/* Chat Interface */}
        <div className="lg:col-span-2">
          <div className="bg-white shadow rounded-lg h-[600px] flex flex-col">
            {/* Chat Header */}
            <div className="px-6 py-4 border-b border-gray-200">
              <div className="flex items-center space-x-3">
                <div className="flex-shrink-0">
                  <div className="w-10 h-10 bg-green-100 rounded-full flex items-center justify-center">
                    <Brain className="h-6 w-6 text-green-600" />
                  </div>
                </div>
                <div>
                  <h3 className="text-lg font-medium text-gray-900">Farm AI Assistant</h3>
                  <p className="text-sm text-gray-500">Ask me anything about your farm</p>
                </div>
              </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-6 space-y-4">
              {chatMessages.length === 0 ? (
                <div className="text-center text-gray-500 py-12">
                  <MessageCircle className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                  <p className="text-lg font-medium">Start a conversation</p>
                  <p className="text-sm">Ask me about your farm's status, get recommendations, or use quick insights above.</p>
                </div>
              ) : (
                chatMessages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex ${message.type === 'user' ? 'justify-end' : 'justify-start'}`}
                  >
                    <div
                      className={`max-w-xs lg:max-w-md px-4 py-2 rounded-lg ${
                        message.type === 'user'
                          ? 'bg-green-600 text-white'
                          : 'bg-gray-100 text-gray-900'
                      }`}
                    >
                      <p className="text-sm whitespace-pre-wrap">{message.content}</p>
                      <p className={`text-xs mt-1 ${
                        message.type === 'user' ? 'text-green-100' : 'text-gray-500'
                      }`}>
                        {message.timestamp.toLocaleTimeString()}
                      </p>
                    </div>
                  </div>
                ))
              )}

              {(chatMutation.isLoading || insightsMutation.isLoading) && (
                <div className="flex justify-start">
                  <div className="bg-gray-100 text-gray-900 px-4 py-2 rounded-lg">
                    <LoadingSpinner size="sm" />
                    <p className="text-sm mt-2">AI is thinking...</p>
                  </div>
                </div>
              )}
            </div>

            {/* Input */}
            <div className="px-6 py-4 border-t border-gray-200">
              <div className="flex space-x-3">
                <input
                  type="text"
                  value={inputMessage}
                  onChange={(e) => setInputMessage(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                  placeholder="Type your message..."
                  className="flex-1 px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
                  disabled={chatMutation.isLoading}
                />
                <button
                  onClick={handleSendMessage}
                  disabled={chatMutation.isLoading || !inputMessage.trim()}
                  className="px-4 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-green-600 hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Send className="h-4 w-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AIInsights;