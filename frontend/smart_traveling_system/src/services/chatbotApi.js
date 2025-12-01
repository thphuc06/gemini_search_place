const API_BASE_URL = import.meta.env.VITE_CHATBOT_API_URL;

// Format response text with markdown-like styling
export const formatResponse = (text) => {
  if (!text) return '';
  
  // Convert **text** to bold
  let formatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
  
  // Convert *text* to italic
  formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
  
  // Convert numbered lists
  formatted = formatted.replace(/^\d+\.\s(.+)$/gm, '<li>$1</li>');
  
  // Convert bullet points
  formatted = formatted.replace(/^[-•]\s(.+)$/gm, '<li>$1</li>');
  
  // Wrap consecutive list items in ul
  formatted = formatted.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');
  
  // Convert line breaks
  formatted = formatted.replace(/\n/g, '<br/>');
  
  return formatted;
};

export const chatbotApi = {
  async sendMessage(message, sessionId = 'user123', userLocation = null) {
    try {
      const requestBody = {
        message,
        session_id: sessionId
      };
      
      if (userLocation && userLocation.latitude && userLocation.longitude) {
        requestBody.user_lat = userLocation.latitude;
        requestBody.user_lon = userLocation.longitude;
      }
      
      // Debug: Log request body
      console.log('📤 API Request Body:', JSON.stringify(requestBody, null, 2));
      
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestBody),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      console.log('📥 API Response:', data);
      return data;
    } catch (error) {
      console.error('Chatbot API Error:', error);
      throw error;
    }
  },

  async getLocationCoordinates(locationName) {
    try {
      const response = await fetch(`${API_BASE_URL}/location?name=${encodeURIComponent(locationName)}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Location API Error:', error);
      throw error;
    }
  },

  async getTravelPlan(formData) {
    try {
      const response = await fetch(`${API_BASE_URL}/api/travel-plan`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(formData),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Travel Plan API Error:', error);
      throw error;
    }
  },

  async saveItinerary(title, content, places, sessionId = 'user123') {
    try {
      const response = await fetch(`${API_BASE_URL}/itinerary/save`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: sessionId,
          title: title,
          content: content,
          places: places
        }),
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Save Itinerary API Error:', error);
      throw error;
    }
  },

  async loadSavedItineraries(sessionId = 'user123') {
    try {
      const response = await fetch(`${API_BASE_URL}/itinerary/list/${sessionId}`, {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data.itineraries || [];
    } catch (error) {
      console.error('Load Itineraries API Error:', error);
      throw error;
    }
  },

  async deleteItinerary(itineraryId, sessionId = 'user123') {
    try {
      const response = await fetch(`${API_BASE_URL}/itinerary/delete/${sessionId}/${itineraryId}`, {
        method: 'DELETE',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      return data;
    } catch (error) {
      console.error('Delete Itinerary API Error:', error);
      throw error;
    }
  },
};
