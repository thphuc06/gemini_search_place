import { useState, useEffect } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Polyline, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import './App.css'
import logo from './assets/logo.svg'
import { chatbotApi, formatResponse } from './services/chatbotApi'

// Fix for default marker icon in React-Leaflet
import L from 'leaflet'
import icon from 'leaflet/dist/images/marker-icon.png'
import iconShadow from 'leaflet/dist/images/marker-shadow.png'

let DefaultIcon = L.icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41]
})

L.Marker.prototype.options.icon = DefaultIcon

const startMarkerIcon = new L.Icon({
  iconUrl: icon,
  shadowUrl: iconShadow,
  iconSize: [25, 41],
  iconAnchor: [12, 41],
  popupAnchor: [1, -34],
  shadowSize: [41, 41],
  className: 'start-marker-red'
})

// Component để điều khiển map từ bên ngoài
function MapController({ center, zoom, bounds }) {
  const map = useMap()

  useEffect(() => {
    if (!bounds) return
    const leafletBounds = L.latLngBounds(bounds)
    map.fitBounds(leafletBounds, { padding: [40, 40] })
  }, [map, bounds])

  useEffect(() => {
    if (bounds || !center || !zoom) return
    map.setView(center, zoom)
  }, [map, center, zoom, bounds])

  return null
}

const computeBoundsFromCoords = (coords) => {
  if (!coords || coords.length === 0) return null
  const lats = coords.map(([lat]) => lat)
  const lons = coords.map(([, lon]) => lon)
  return [
    [Math.min(...lats), Math.min(...lons)],
    [Math.max(...lats), Math.max(...lons)]
  ]
}

const getBoundsCenter = (bounds) => {
  if (!bounds) return null
  const [[southLat, westLon], [northLat, eastLon]] = bounds
  return [
    (southLat + northLat) / 2,
    (westLon + eastLon) / 2
  ]
}

const buildLocationId = (loc, fallbackIndex = 0) => {
  if (loc && loc.id !== undefined && loc.id !== null && loc.id !== '') {
    return `loc-${loc.id}`
  }
  const latPart = loc && loc.lat !== undefined ? loc.lat : 'na'
  const lonPart = loc && loc.lon !== undefined ? loc.lon : 'na'
  return `loc-${latPart}-${lonPart}-${fallbackIndex}`
}

function App() {
  const [messages, setMessages] = useState([
    { id: 1, text: 'Xin chào! Tôi có thể giúp gì cho bạn?', sender: 'bot' }
  ])
  const [inputValue, setInputValue] = useState('')
  const [activeTab, setActiveTab] = useState('chatbot') // 'chatbot', 'form', or 'saved'
  const [isLoading, setIsLoading] = useState(false)
  
  // Map state
  const [mapCenter, setMapCenter] = useState([21.0285, 105.8542])
  const [mapZoom, setMapZoom] = useState(13)
  const [mapBounds, setMapBounds] = useState(null)
  const [markers, setMarkers] = useState([
    { position: [21.0285, 105.8542], label: 'Hà Nội, Việt Nam', type: 'default' }
  ])
  
  // Itinerary state
  const [savedItineraries, setSavedItineraries] = useState([])
  const [selectedItinerary, setSelectedItinerary] = useState(null)
  const [userLocation, setUserLocation] = useState(null)
  const [manualLocation, setManualLocation] = useState({ lat: '', lon: '' })
  const [manualAddress, setManualAddress] = useState('')
  const [inputMode, setInputMode] = useState('coordinates') // 'coordinates' or 'address'
  const [routeCoordinates, setRouteCoordinates] = useState([])
  const [isRouting, setIsRouting] = useState(false)
  const [activeLocationId, setActiveLocationId] = useState(null)
  
  // Form state
  const [formData, setFormData] = useState({
    destination: '',
    startDate: '',
    endDate: '',
    budget: '',
    travelers: '1'
  })

  // Load saved itineraries khi component mount
  useEffect(() => {
    loadItineraries()
  }, [])

  const loadItineraries = async () => {
    try {
      const itineraries = await chatbotApi.loadSavedItineraries()
      setSavedItineraries(itineraries)
    } catch (error) {
      console.error('Error loading itineraries:', error)
    }
  }

  // Xử lý click vào tên địa điểm (nhận trực tiếp lat, lon từ data)
  const handleLocationClick = (lat, lon, name, imageUrl, locationId) => {
    const newPosition = [lat, lon]
    setMapBounds(null)
    setMapCenter(newPosition)
    setMapZoom(16)
    
    setMarkers((prevMarkers) => {
      if (!Array.isArray(prevMarkers) || prevMarkers.length === 0) {
        return [{ position: newPosition, label: name, type: 'default', locId: locationId || null }]
      }

      const filtered = prevMarkers.filter((marker) => {
        if (!marker) return false
        if (marker.type === 'start') return true
        if (locationId && marker.locId) {
          return marker.locId !== locationId
        }
        if (Array.isArray(marker.position) && marker.position.length === 2) {
          const [markerLat, markerLon] = marker.position
          return markerLat !== lat || markerLon !== lon
        }
        return true
      })

      return [
        ...filtered,
        { position: newPosition, label: name, type: 'default', locId: locationId || null }
      ]
    })
    
    if (locationId && imageUrl) {
      setActiveLocationId((prev) => (prev === locationId ? null : locationId))
    } else {
      setActiveLocationId(null)
    }
  }

  useEffect(() => {
    const previews = document.querySelectorAll('.location-inline-preview')
    previews.forEach((preview) => {
      const locId = preview.getAttribute('data-loc-id')
      if (activeLocationId && locId === activeLocationId) {
        preview.style.display = 'block'
      } else {
        preview.style.display = 'none'
      }
    })
  }, [activeLocationId, messages])

  // Format response với location list từ query_results
  const formatResponseWithLocations = (text, locations = []) => {
    let formatted = formatResponse(text)
    
    // Nếu có locations từ backend, thêm vào cuối message
    if (locations && locations.length > 0) {
      formatted += '<div class="location-list">'
      locations.forEach((loc, index) => {
        const locId = buildLocationId(loc, index)
        formatted += `
          <div class="location-item clickable-location" data-lat="${loc.lat}" data-lon="${loc.lon}" data-name="${loc.name}" data-image="${loc.image_url || ''}" data-loc-id="${locId}">
            <div class="location-header">
              <span class="location-name">
                ${loc.name}
              </span>
              <span class="location-rating">${loc.rating || 'N/A'} (${loc.rating_count || 0})</span>
            </div>
            <div class="location-details">
              <span class="location-type">${loc.category || loc.type || ''}</span>
              <span class="location-address">${loc.address || ''}</span>
              ${loc.price ? `<span class="location-price">${loc.price}</span>` : ''}
            </div>
            ${loc.image_url ? `<div class="location-inline-preview" data-loc-id="${locId}"><img src="${loc.image_url}" alt="${loc.name}" /></div>` : ''}
          </div>
        `
      })
      formatted += '</div>'
    }
    
    return formatted
  }

  const handleSendMessage = async (e) => {
    e.preventDefault()
    if (inputValue.trim() === '' || isLoading) return

    const newMessage = {
      id: messages.length + 1,
      text: inputValue,
      sender: 'user'
    }

    setMessages([...messages, newMessage])
    const userInput = inputValue
    setInputValue('')
    setIsLoading(true)

    try {
      // Gọi API chatbot
      const response = await chatbotApi.sendMessage(userInput)
      
      // Format response text - thay \n thành <br> và giữ format
      const formattedText = response.response || response.message || 'Xin lỗi, tôi không hiểu câu hỏi của bạn.'
      
      const botResponse = {
        id: messages.length + 2,
        text: formattedText,
        sender: 'bot',
        locations: response.query_results || [], // Lưu locations từ backend
        canSave: response.is_itinerary === true // Sử dụng is_itinerary từ backend
      }
      setMessages(prev => [...prev, botResponse])
      
      // Nếu có locations, tự động thêm markers lên map
      if (response.query_results && response.query_results.length > 0) {
        const newMarkers = response.query_results.map((loc, index) => ({
          position: [loc.lat, loc.lon],
          label: loc.name,
          data: loc,
          type: 'default',
          locId: buildLocationId(loc, index)
        }))
        setMarkers(prev => [...prev, ...newMarkers])
      }
    } catch (error) {
      console.error('Error calling chatbot API:', error)
      const errorMessage = {
        id: messages.length + 2,
        text: 'Xin lỗi, đã có lỗi xảy ra. Vui lòng thử lại sau.',
        sender: 'bot'
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleFormChange = (e) => {
    const { name, value } = e.target
    setFormData(prev => ({
      ...prev,
      [name]: value
    }))
  }

  const handleFormSubmit = async (e) => {
    e.preventDefault()
    setIsLoading(true)
    
    try {
      const response = await chatbotApi.getTravelPlan(formData)
      console.log('Travel plan response:', response)
      alert(`Kế hoạch du lịch đã được tạo! Kiểm tra console để xem chi tiết.`)
    } catch (error) {
      console.error('Error submitting form:', error)
      alert('Xin lỗi, đã có lỗi xảy ra. Vui lòng thử lại sau.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleManualLocationChange = (e) => {
    const { name, value } = e.target
    setManualLocation((prev) => ({
      ...prev,
      [name]: value
    }))
  }

  const geocodeAddress = async (address) => {
    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(address)}&limit=1`,
        {
          headers: {
            'User-Agent': 'VietSpot Travel App'
          }
        }
      )
      const data = await response.json()
      if (data && data.length > 0) {
        return {
          lat: parseFloat(data[0].lat),
          lon: parseFloat(data[0].lon)
        }
      }
      throw new Error('Không tìm thấy địa chỉ')
    } catch (error) {
      console.error('Geocoding error:', error)
      throw error
    }
  }

  const handleDetectLocation = () => {
    if (!navigator.geolocation) {
      alert('Trình duyệt không hỗ trợ lấy vị trí tự động. Vui lòng nhập tay tọa độ.')
      return
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude } = position.coords
        setUserLocation({ lat: latitude, lon: longitude, source: 'auto' })
        setManualLocation({ lat: latitude.toFixed(6), lon: longitude.toFixed(6) })

        const currentPosition = [latitude, longitude]
        setMapBounds(null)
        setMapCenter(currentPosition)
        setMapZoom(15)
        setMarkers((prev) => {
          const otherMarkers = prev.filter((marker) => marker.type !== 'start')
          return [
            { position: currentPosition, label: 'Vị trí hiện tại của bạn', type: 'start' },
            ...otherMarkers
          ]
        })

        alert('Đã lấy vị trí hiện tại của bạn!')
      },
      (error) => {
        console.error('Geolocation error:', error)
        alert('Không thể lấy vị trí. Vui lòng nhập tọa độ thủ công.')
      },
      { enableHighAccuracy: true }
    )
  }

  const buildRouteFromLocation = async (startLat, startLon, itinerary) => {
    if (!itinerary || !itinerary.places || itinerary.places.length === 0) {
      alert('Lịch trình chưa có danh sách địa điểm.')
      return
    }

    const waypoints = [
      [startLon, startLat],
      ...itinerary.places.map((place) => [place.lon, place.lat])
    ]
    const waypointParam = waypoints.map(([lon, lat]) => `${lon},${lat}`).join(';')
    
    // Thử nhiều OSRM servers với timeout dài hơn
    const servers = [
      `https://routing.openstreetmap.de/routed-car/route/v1/driving/${waypointParam}?overview=full&geometries=geojson`,
      `https://router.project-osrm.org/route/v1/driving/${waypointParam}?overview=full&geometries=geojson`
    ]
    
    let response = null
    let lastError = null
    
    for (const url of servers) {
      try {
        console.log('⏳ Trying:', url)
        response = await fetch(url, { 
          signal: AbortSignal.timeout(30000) // Tăng lên 30 giây
        })
        if (response.ok) {
          console.log('✅ Success with:', url)
          break
        }
      } catch (error) {
        console.error('❌ Failed:', url, error.message)
        lastError = error
        continue
      }
    }
    
    // Nếu tất cả servers đều fail, vẽ đường thẳng
    if (!response || !response.ok) {
      console.warn('⚠️ All OSRM servers failed, drawing straight lines')
      const straightLine = waypoints.map(([lon, lat]) => [lat, lon])
      const straightLineBounds = computeBoundsFromCoords(straightLine)
      setRouteCoordinates(straightLine)
      setMarkers([
        { position: [startLat, startLon], label: 'Điểm xuất phát của bạn', type: 'start' },
        ...itinerary.places.map((place, index) => ({
          position: [place.lat, place.lon],
          label: place.name,
          data: place,
          type: 'default',
          locId: buildLocationId(place, index)
        }))
      ])
      setMapBounds(straightLineBounds)
      const straightLineCenter = getBoundsCenter(straightLineBounds)
      if (straightLineCenter) {
        setMapCenter(straightLineCenter)
      }
      setMapZoom(11)
      return // Thoát sớm
    }

    const data = await response.json()
    if (!data.routes || data.routes.length === 0) {
      throw new Error('OpenStreetMap không trả về tuyến đường phù hợp')
    }

    const osrmCoordinates = data.routes[0].geometry.coordinates.map(([lon, lat]) => [lat, lon])

    console.log('🗺️ Route data:', {
      totalPoints: osrmCoordinates.length,
      firstPoint: osrmCoordinates[0],
      lastPoint: osrmCoordinates[osrmCoordinates.length - 1]
    })

    const routeBounds = computeBoundsFromCoords(osrmCoordinates)
    setRouteCoordinates(osrmCoordinates)
    setMarkers([
      { position: [startLat, startLon], label: 'Điểm xuất phát của bạn', type: 'start' },
      ...itinerary.places.map((place, index) => ({
        position: [place.lat, place.lon],
        label: place.name,
        data: place,
        type: 'default',
        locId: buildLocationId(place, index)
      }))
    ])
    
    setMapBounds(routeBounds)
    const boundsCenter = getBoundsCenter(routeBounds)
    if (boundsCenter) {
      setMapCenter(boundsCenter)
    }
    setMapZoom(12) // Zoom để thấy toàn bộ route
  }

  const handleShowDirections = async () => {
    if (!selectedItinerary) {
      alert('Vui lòng mở chi tiết một lịch trình trước.')
      return
    }

    let startLat = null
    let startLon = null

    try {
      setIsRouting(true)

      // Nếu chế độ địa chỉ thô, geocode trước
      if (inputMode === 'address') {
        if (!manualAddress.trim()) {
          alert('Vui lòng nhập địa chỉ.')
          setIsRouting(false)
          return
        }
        const coords = await geocodeAddress(manualAddress)
        startLat = coords.lat
        startLon = coords.lon
        // Cập nhật lại ô lat/lon cho người dùng thấy
        setManualLocation({ lat: startLat.toFixed(6), lon: startLon.toFixed(6) })
      } else {
        // Chế độ tọa độ
        if (manualLocation.lat && manualLocation.lon) {
          startLat = parseFloat(manualLocation.lat)
          startLon = parseFloat(manualLocation.lon)
        } else if (userLocation) {
          startLat = userLocation.lat
          startLon = userLocation.lon
        }

        if (!startLat || !startLon || Number.isNaN(startLat) || Number.isNaN(startLon)) {
          alert('Vui lòng lấy vị trí hiện tại hoặc nhập tọa độ hợp lệ (lat, lon).')
          setIsRouting(false)
          return
        }
      }

      await buildRouteFromLocation(startLat, startLon, selectedItinerary)
    } catch (error) {
      console.error('Error building route:', error)
      alert(error.message || 'Không thể tạo tuyến đường từ OpenStreetMap.')
    } finally {
      setIsRouting(false)
    }
  }

  const lastBotMessage = messages[messages.length - 1]
  const shouldShowSaveButton =
    lastBotMessage && lastBotMessage.sender === 'bot' && lastBotMessage.canSave
  const routeStatusText = isRouting
    ? 'Đang tạo tuyến đường từ OpenStreetMap...'
    : routeCoordinates.length > 1
      ? 'Đang hiển thị tuyến đường từ OpenStreetMap'
      : 'Chưa có tuyến đường'

  // Lưu lịch trình
  const handleSaveItinerary = async (title, content, places) => {
    try {
      setIsLoading(true)
      await chatbotApi.saveItinerary(title, content, places)
      alert('Đã lưu lịch trình thành công!')
      await loadItineraries() // Reload danh sách
    } catch (error) {
      console.error('Error saving itinerary:', error)
      alert('Xin lỗi, không thể lưu lịch trình.')
    } finally {
      setIsLoading(false)
    }
  }

  // Xóa lịch trình
  const handleDeleteItinerary = async (itineraryId) => {
    if (!confirm('Bạn có chắc muốn xóa lịch trình này?')) return

    try {
      setIsLoading(true)
      await chatbotApi.deleteItinerary(itineraryId)
      alert('Đã xóa lịch trình!')
      await loadItineraries()
    } catch (error) {
      console.error('Error deleting itinerary:', error)
      alert('Xin lỗi, không thể xóa lịch trình.')
    } finally {
      setIsLoading(false)
    }
  }

  // Xem chi tiết lịch trình đã lưu
  const handleViewItinerary = (itinerary) => {
    setSelectedItinerary(itinerary)
    setRouteCoordinates([])
    setMapBounds(null)
    setManualLocation({ lat: '', lon: '' })
    setManualAddress('')
    setInputMode('coordinates')

    if (itinerary.places && itinerary.places.length > 0) {
      const newMarkers = itinerary.places.map((loc, index) => ({
        position: [loc.lat, loc.lon],
        label: loc.name,
        data: loc,
        type: 'default',
        locId: buildLocationId(loc, index)
      }))
      setMarkers(newMarkers)
      setMapCenter([itinerary.places[0].lat, itinerary.places[0].lon])
      setMapZoom(13)
    }
  }

  const handleCloseItinerary = () => {
    setSelectedItinerary(null)
  }

  return (
    <>
    <div className="app-container">
      {/* Bottom Section - Map and Panel */}
      <div className="bottom-section">
        {/* Map */}
        <div className="right-side">
          <MapContainer 
            center={mapCenter} 
            zoom={mapZoom} 
            style={{ height: '100%', width: '100%' }}
          >
            <MapController center={mapCenter} zoom={mapZoom} bounds={mapBounds} />
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            {routeCoordinates.length > 1 && (
              <Polyline
                positions={routeCoordinates}
                pathOptions={{ 
                  color: '#da251d', 
                  weight: 6, 
                  opacity: 1,
                  dashArray: '10, 5'
                }}
              />
            )}
            {markers.filter((marker) => {
              if (!Array.isArray(marker.position) || marker.position.length !== 2) {
                return false
              }
              const [lat, lon] = marker.position
              return Number.isFinite(lat) && Number.isFinite(lon)
            }).map((marker, index) => {
              const markerProps = marker.type === 'start' ? { icon: startMarkerIcon } : {}
              return (
                <Marker 
                  key={index} 
                  position={marker.position}
                  {...markerProps}
                >
                <Popup>
                  {marker.label}
                </Popup>
                </Marker>
              )
            })}
          </MapContainer>
        </div>

        {/* Side Panel - Chatbot & Form */}
        <div className="side-panel">
        {/* Tab Navigation */}
        <div className="tab-navigation">
          <button 
            className={`tab-btn ${activeTab === 'chatbot' ? 'active' : ''}`}
            onClick={() => setActiveTab('chatbot')}
          >
            Chatbot
          </button>
          <button 
            className={`tab-btn ${activeTab === 'form' ? 'active' : ''}`}
            onClick={() => setActiveTab('form')}
          >
            Điền Form
          </button>
          <button 
            className={`tab-btn ${activeTab === 'saved' ? 'active' : ''}`}
            onClick={() => setActiveTab('saved')}
          >
            Đã lưu
          </button>
        </div>

        {/* Tab Content */}
        <div className="tab-content">
          {/* Chatbot Tab */}
          {activeTab === 'chatbot' && (
            <div className="chatbot-tab">
              <div className="chatbot-messages" onClick={(e) => {
                const locationElement = e.target.closest('.clickable-location')
                if (!locationElement) return

                const lat = parseFloat(locationElement.dataset.lat)
                const lon = parseFloat(locationElement.dataset.lon)
                const name = locationElement.dataset.name
                const imageUrl = locationElement.dataset.image
                const locId = locationElement.dataset.locId

                if (lat && lon) {
                  handleLocationClick(lat, lon, name, imageUrl, locId)
                }
              }}>
                {messages.map((message) => (
                  <div 
                    key={message.id} 
                    className={`message ${message.sender}`}
                  >
                    <div 
                      className="message-bubble"
                      dangerouslySetInnerHTML={{ 
                        __html: message.sender === 'bot' ? formatResponseWithLocations(message.text, message.locations) : message.text 
                      }}
                    />
                  </div>
                ))}
                  {shouldShowSaveButton && (
                    <div className="message bot">
                      <button 
                        className="save-itinerary-btn"
                        onClick={() => handleSaveItinerary(
                          lastBotMessage.title || `Lịch trình ${new Date().toLocaleDateString('vi-VN')}`,
                          lastBotMessage.text,
                          lastBotMessage.locations
                        )}
                        disabled={isLoading}
                      >
                        💾 Lưu lịch trình
                      </button>
                    </div>
                  )}
                {isLoading && (
                  <div className="message bot">
                    <div className="message-bubble">
                      <span className="typing-indicator">Đang trả lời...</span>
                    </div>
                  </div>
                )}
              </div>

              <form className="chatbot-input" onSubmit={handleSendMessage}>
                <input
                  type="text"
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  placeholder="Nhập tin nhắn..."
                  disabled={isLoading}
                />
                <button type="submit" disabled={isLoading}>{isLoading ? 'Đang chờ...' : 'Gửi'}</button>
              </form>
            </div>
          )}

          {/* Form Tab */}
          {activeTab === 'form' && (
            <div className="form-tab">
              <h3>Thông tin chuyến đi</h3>
              <form onSubmit={handleFormSubmit}>
                <div className="form-group">
                  <label htmlFor="destination">Điểm đến</label>
                  <input
                    type="text"
                    id="destination"
                    name="destination"
                    value={formData.destination}
                    onChange={handleFormChange}
                    placeholder="Nhập điểm đến..."
                    required
                  />
                </div>

                <div className="form-row">
                  <div className="form-group">
                    <label htmlFor="startDate">Ngày đi</label>
                    <input
                      type="date"
                      id="startDate"
                      name="startDate"
                      value={formData.startDate}
                      onChange={handleFormChange}
                      required
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="endDate">Ngày về</label>
                    <input
                      type="date"
                      id="endDate"
                      name="endDate"
                      value={formData.endDate}
                      onChange={handleFormChange}
                      required
                    />
                  </div>
                </div>

                <div className="form-group">
                  <label htmlFor="budget">Ngân sách (VNĐ)</label>
                  <input
                    type="number"
                    id="budget"
                    name="budget"
                    value={formData.budget}
                    onChange={handleFormChange}
                    placeholder="Nhập ngân sách..."
                    required
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="travelers">Số người đi</label>
                  <select
                    id="travelers"
                    name="travelers"
                    value={formData.travelers}
                    onChange={handleFormChange}
                    required
                  >
                    <option value="1">1 người</option>
                    <option value="2">2 người</option>
                    <option value="3">3 người</option>
                    <option value="4">4 người</option>
                    <option value="5+">5+ người</option>
                  </select>
                </div>

                <button type="submit" className="submit-btn" disabled={isLoading}>
                  {isLoading ? 'Đang xử lý...' : 'Tìm kiếm chuyến đi'}
                </button>
              </form>
            </div>
          )}

          {/* Saved Itineraries Tab */}
          {activeTab === 'saved' && (
            <div className="saved-tab">
              <h3>Lịch trình đã lưu</h3>
              <div className="saved-list">
                {savedItineraries.length === 0 ? (
                  <p className="empty-message">Chưa có lịch trình nào được lưu</p>
                ) : (
                  savedItineraries.map((itinerary) => (
                    <div key={itinerary.id} className="saved-item">
                      <div className="saved-header">
                        <h4>{itinerary.title}</h4>
                        <div className="saved-actions">
                          <button 
                            onClick={() => handleViewItinerary(itinerary)}
                            className="load-btn"
                            title="Xem lịch trình"
                          >
                            Xem
                          </button>
                          <button 
                            onClick={() => handleDeleteItinerary(itinerary.id)}
                            className="delete-btn"
                            title="Xóa lịch trình"
                          >
                            Xóa
                          </button>
                        </div>
                      </div>
                      <p className="saved-preview">{itinerary.places?.length || 0} địa điểm</p>
                      <p className="saved-date">
                        {itinerary.created_at ? new Date(itinerary.created_at).toLocaleDateString('vi-VN') : ''}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      </div>
      </div>
    </div>
      {selectedItinerary && (
        <div className="itinerary-overlay" onClick={handleCloseItinerary}>
          <div className="itinerary-modal" onClick={(e) => e.stopPropagation()}>
            <div className="itinerary-modal-header">
              <div>
                <p className="itinerary-date">
                  {selectedItinerary.created_at ? new Date(selectedItinerary.created_at).toLocaleString('vi-VN') : 'Lịch trình đã lưu'}
                </p>
                <h3>{selectedItinerary.title || 'Chi tiết lịch trình'}</h3>
              </div>
            </div>

            <div className="itinerary-modal-body">
              <div className="direction-controls">
                <div className="direction-header">
                  <h4>Chỉ đường đến các điểm trong lịch trình</h4>
                  <span className="direction-status">{routeStatusText}</span>
                </div>
                <div className="direction-actions">
                  <div className="direction-buttons-row">
                    <button className="detect-location-btn" onClick={handleDetectLocation}>
                      Vị trí hiện tại
                    </button>
                    <button 
                      className="toggle-input-mode-btn" 
                      onClick={() => setInputMode(inputMode === 'coordinates' ? 'address' : 'coordinates')}
                      title="Chuyển đổi giữa tọa độ và địa chỉ"
                    >
                      {inputMode === 'coordinates' ? 'Chuyển sang Địa chỉ' : 'Chuyển sang Tọa độ'}
                    </button>
                  </div>
                  {inputMode === 'coordinates' ? (
                    <div className="manual-location-inputs">
                      <input
                        type="number"
                        step="any"
                        name="lat"
                        value={manualLocation.lat}
                        onChange={handleManualLocationChange}
                        placeholder="Vĩ độ (lat)"
                      />
                      <input
                        type="number"
                        step="any"
                        name="lon"
                        value={manualLocation.lon}
                        onChange={handleManualLocationChange}
                        placeholder="Kinh độ (lon)"
                      />
                    </div>
                  ) : (
                    <div className="manual-address-input">
                      <input
                        type="text"
                        value={manualAddress}
                        onChange={(e) => setManualAddress(e.target.value)}
                        placeholder="Nhập địa chỉ (VD: 54 Nguyễn Chí Thanh, Hà Nội)"
                      />
                    </div>
                  )}
                  <button className="show-direction-btn" onClick={handleShowDirections} disabled={isRouting}>
                    Tạo tuyến đường
                  </button>
                </div>
                <p className="direction-hint">
                  {inputMode === 'coordinates' 
                    ? 'Cho phép truy cập vị trí hoặc nhập tay tọa độ (ví dụ: 10.7626, 106.6602) rồi bấm "Tạo tuyến đường".'
                    : 'Nhập địa chỉ đầy đủ (ví dụ: "54 Nguyễn Chí Thanh, Hà Nội") để hệ thống tự động chuyển đổi sang tọa độ.'}
                </p>
              </div>

              <div className="itinerary-description" dangerouslySetInnerHTML={{ __html: formatResponse(selectedItinerary.content) }} />

              <div className="itinerary-table-wrapper">
                {selectedItinerary.places && selectedItinerary.places.length > 0 ? (
                  <table className="itinerary-table">
                    <thead>
                      <tr>
                        <th>#</th>
                        <th>Ảnh</th>
                        <th>Địa điểm</th>
                        <th>Danh mục</th>
                        <th>Đánh giá</th>
                        <th>Giá</th>
                        <th>Địa chỉ</th>
                      </tr>
                    </thead>
                    <tbody>
                      {selectedItinerary.places.map((place, index) => (
                        <tr 
                          key={place.id || `${place.name}-${index}`} 
                          className="place-row"
                          onClick={() => {
                            if (place.lat && place.lon) {
                              handleLocationClick(place.lat, place.lon, place.name, place.image_url)
                            }
                          }}
                        >
                          <td>{index + 1}</td>
                          <td className="place-image-cell">
                            {place.image_url ? (
                              <div className="place-image-wrapper">
                                <img src={place.image_url} alt={place.name} className="place-thumbnail" />
                              </div>
                            ) : (
                              <span className="no-image">-</span>
                            )}
                          </td>
                          <td>{place.name}</td>
                          <td>{place.category || place.type || 'N/A'}</td>
                          <td>{place.rating ? `${place.rating} (${place.rating_count || 0})` : 'N/A'}</td>
                          <td>{place.price || 'N/A'}</td>
                          <td>{place.address || 'Đang cập nhật'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <p className="empty-message">Lịch trình này chưa có danh sách địa điểm.</p>
                )}
              </div>
            </div>

            <div className="itinerary-modal-actions">
              <button className="close-btn" onClick={handleCloseItinerary}>Đóng</button>
            </div>
          </div>
        </div>
      )}
    </>
  )
}

export default App
