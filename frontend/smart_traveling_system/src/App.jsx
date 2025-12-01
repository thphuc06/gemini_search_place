import { useState, useEffect, useRef } from 'react'
import Map, { Marker, Popup, Layer, Source } from 'react-map-gl/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import './App.css'
import logo from './assets/logo.svg'
import { chatbotApi, formatResponse } from './services/chatbotApi'
import polyline from '@mapbox/polyline'

const TRACKASIA_API_KEY = import.meta.env.VITE_TRACKASIA_API_KEY

// Generate UUID v4
const generateUUID = () => {
  if (crypto && crypto.randomUUID) {
    return crypto.randomUUID()
  }
  // Fallback for older browsers
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
    const r = Math.random() * 16 | 0
    const v = c == 'x' ? r : (r & 0x3 | 0x8)
    return v.toString(16)
  })
}

const getBoundsCenter = (bounds) => {
  if (!bounds) return null
  const [[southLat, westLon], [northLat, eastLon]] = bounds
  return [
    (westLon + eastLon) / 2,
    (southLat + northLat) / 2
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
  const mapRef = useRef(null)
  const [messages, setMessages] = useState([
    { id: 1, text: 'Xin chào! Tôi có thể giúp gì cho bạn?', sender: 'bot' }
  ])
  const [inputValue, setInputValue] = useState('')
  const [activeTab, setActiveTab] = useState('chatbot')
  const [isLoading, setIsLoading] = useState(false)
  
  // Map state
  const [viewState, setViewState] = useState({
    longitude: 105.8542,
    latitude: 21.0285,
    zoom: 13
  })
  const [markers, setMarkers] = useState([
    { position: [105.8542, 21.0285], label: 'Hà Nội, Việt Nam', type: 'default' }
  ])
  const [selectedMarker, setSelectedMarker] = useState(null)
  
  // Itinerary state
  const [savedItineraries, setSavedItineraries] = useState([])
  const [selectedItinerary, setSelectedItinerary] = useState(null)
  const [userLocation, setUserLocation] = useState(null)
  const [manualLocation, setManualLocation] = useState({ lat: '', lon: '' })
  const [manualAddress, setManualAddress] = useState('')
  const [inputMode, setInputMode] = useState('coordinates')
  const [routeCoordinates, setRouteCoordinates] = useState([])
  const [isRouting, setIsRouting] = useState(false)
  const [activeLocationId, setActiveLocationId] = useState(null)
  const [activeMessageId, setActiveMessageId] = useState(null)
  const [selectedLocationId, setSelectedLocationId] = useState(null)
  const [routeCache, setRouteCache] = useState({})
  
  // User location sharing state
  const [currentUserLocation, setCurrentUserLocation] = useState(null)
  const [locationInputMode, setLocationInputMode] = useState('none') // 'none', 'gps', 'address'
  const [locationAddressInput, setLocationAddressInput] = useState('')
  
  // Form state
  const [formData, setFormData] = useState({
    destination: '',
    startDate: '',
    endDate: '',
    budget: '',
    travelers: '1'
  })

  useEffect(() => {
    loadItineraries()
    
    // Initialize or retrieve session ID from localStorage
    let sessionId = localStorage.getItem('vietspot_session_id')
    if (!sessionId) {
      sessionId = generateUUID()
      localStorage.setItem('vietspot_session_id', sessionId)
      console.log('🆕 Generated new session ID:', sessionId)
    } else {
      console.log('♻️ Retrieved existing session ID:', sessionId)
    }
  }, [])

  const loadItineraries = async () => {
    try {
      const sessionId = localStorage.getItem('vietspot_session_id') || generateUUID()
      const itineraries = await chatbotApi.loadSavedItineraries(sessionId)
      setSavedItineraries(itineraries)
    } catch (error) {
      console.error('Error loading itineraries:', error)
    }
  }

  const handleLocationClick = (lat, lon, name, imageUrl, locationId, messageId) => {
    setViewState({
      longitude: lon,
      latitude: lat,
      zoom: 16
    })
    
    setRouteCoordinates([])

    const effectiveLocationId = locationId || `manual-${lat}-${lon}-${name || ''}`
    setSelectedLocationId(effectiveLocationId)
    
    if (messageId && activeMessageId !== messageId) {
      setActiveMessageId(messageId)
      const message = messages.find((m) => m.id === messageId)
      if (message && Array.isArray(message.locations) && message.locations.length > 0) {
        const messageMarkers = message.locations.map((loc, index) => ({
          position: [loc.lon, loc.lat],
          label: loc.name,
          data: loc,
          type: 'default',
          locId: buildLocationId(loc, index)
        }))
        setMarkers(messageMarkers)
      } else {
        setMarkers([{ position: [lon, lat], label: name, type: 'default', locId: effectiveLocationId }])
      }
    }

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
        preview.style.visibility = 'visible'
        preview.style.opacity = '1'
      } else {
        preview.style.display = 'none'
        preview.style.visibility = 'hidden'
        preview.style.opacity = '0'
      }
    })
    
    // Handle image gallery dots
    const dots = document.querySelectorAll('.dot')
    const handleDotClick = (e) => {
      const dot = e.currentTarget
      const index = parseInt(dot.getAttribute('data-index'))
      const preview = dot.closest('.location-inline-preview')
      const images = preview.querySelectorAll('.preview-image')
      const allDots = preview.querySelectorAll('.dot')
      
      // Update active image
      images.forEach((img, idx) => {
        if (idx === index) {
          img.classList.add('active')
        } else {
          img.classList.remove('active')
        }
      })
      
      // Update active dot
      allDots.forEach((d, idx) => {
        if (idx === index) {
          d.classList.add('active')
        } else {
          d.classList.remove('active')
        }
      })
    }
    
    dots.forEach((dot) => {
      dot.removeEventListener('click', handleDotClick)
      dot.addEventListener('click', handleDotClick)
    })
    
    // Handle thumbnail hover to change preview
    const thumbnails = document.querySelectorAll('.location-thumbnail')
    const handleThumbnailHover = (e) => {
      const thumbnail = e.currentTarget
      const index = parseInt(thumbnail.getAttribute('data-index'))
      const locationItem = thumbnail.closest('.location-item')
      const preview = locationItem.querySelector('.location-inline-preview')
      
      if (preview) {
        const images = preview.querySelectorAll('.preview-image')
        const allDots = preview.querySelectorAll('.dot')
        
        // Update active image
        images.forEach((img, idx) => {
          if (idx === index) {
            img.classList.add('active')
          } else {
            img.classList.remove('active')
          }
        })
        
        // Update active dot
        allDots.forEach((d, idx) => {
          if (idx === index) {
            d.classList.add('active')
          } else {
            d.classList.remove('active')
          }
        })
      }
    }
    
    thumbnails.forEach((thumb) => {
      thumb.removeEventListener('mouseenter', handleThumbnailHover)
      thumb.addEventListener('mouseenter', handleThumbnailHover)
    })
    
    // Handle route-to-location button clicks
    const routeBtns = document.querySelectorAll('.route-to-location-btn')
    const handleRouteClick = async (e) => {
      e.stopPropagation()
      const btn = e.currentTarget
      const destLat = parseFloat(btn.getAttribute('data-lat'))
      const destLon = parseFloat(btn.getAttribute('data-lon'))
      const destName = btn.getAttribute('data-name')
      
      if (!currentUserLocation) {
        alert('Vui lòng chia sẻ vị trí của bạn trước!')
        return
      }
      
      try {
        setIsRouting(true)
        const startLon = currentUserLocation.longitude
        const startLat = currentUserLocation.latitude
        
        const url = `https://maps.track-asia.com/route/v2/directions/json?key=${TRACKASIA_API_KEY}&origin=${startLat},${startLon}&destination=${destLat},${destLon}&vehicle=car`
        console.log('🔍 Routing URL:', url)
        
        const response = await fetch(url, {
          headers: {
            'Accept': 'application/json'
          }
        })
        
        console.log('📡 Response status:', response.status)
        
        if (!response.ok) {
          const text = await response.text()
          console.error('Response error:', text)
          alert(`API error: ${response.status}`)
          return
        }
        
        const data = await response.json()
        console.log('✅ Routing data:', JSON.stringify(data, null, 2))
        
        if (data && data.paths && data.paths.length > 0) {
          const decodedCoords = polyline.decode(data.paths[0].points)
          const coords = decodedCoords.map(([lat, lon]) => [lon, lat])
          setRouteCoordinates(coords)
          
          // Zoom to show both user location and destination
          setViewState({
            longitude: (startLon + destLon) / 2,
            latitude: (startLat + destLat) / 2,
            zoom: 13
          })
          
          console.log(`✅ Route created: ${destName}`)
        } else if (data && data.routes && data.routes.length > 0) {
          // Alternative structure for Track Asia API
          console.log('Using routes structure')
          const route = data.routes[0]
          if (route.overview_polyline && route.overview_polyline.points) {
            const decodedCoords = polyline.decode(route.overview_polyline.points)
            const coords = decodedCoords.map(([lat, lon]) => [lon, lat])
            setRouteCoordinates(coords)
            
            setViewState({
              longitude: (startLon + destLon) / 2,
              latitude: (startLat + destLat) / 2,
              zoom: 13
            })
            
            console.log(`✅ Route created: ${destName}`)
          } else if (route.geometry) {
            const decodedCoords = polyline.decode(route.geometry)
            const coords = decodedCoords.map(([lat, lon]) => [lon, lat])
            setRouteCoordinates(coords)
            
            setViewState({
              longitude: (startLon + destLon) / 2,
              latitude: (startLat + destLat) / 2,
              zoom: 13
            })
            
            console.log(`✅ Route created: ${destName}`)
          } else {
            console.error('No geometry in route:', route)
            alert('Không tìm thấy đường đi.')
          }
        } else {
          console.error('Invalid response structure:', data)
          console.error('Has paths?', !!data.paths, 'Has routes?', !!data.routes)
          alert('Không thể tạo đường đi. Vui lòng thử lại.')
        }
      } catch (error) {
        console.error('Routing error:', error)
        alert('Lỗi khi tạo đường đi.')
      } finally {
        setIsRouting(false)
      }
    }
    
    routeBtns.forEach((btn) => {
      btn.removeEventListener('click', handleRouteClick)
      btn.addEventListener('click', handleRouteClick)
    })
    
    return () => {
      dots.forEach((dot) => {
        dot.removeEventListener('click', handleDotClick)
      })
      thumbnails.forEach((thumb) => {
        thumb.removeEventListener('mouseenter', handleThumbnailHover)
      })
      routeBtns.forEach((btn) => {
        btn.removeEventListener('click', handleRouteClick)
      })
    }
  }, [activeLocationId, messages.length, currentUserLocation])

  const formatResponseWithLocations = (text, locations = [], messageId) => {
    let formatted = formatResponse(text)
    
    if (locations && locations.length > 0) {
      formatted += '<div class="location-list">'
      locations.forEach((loc, index) => {
        const locId = buildLocationId(loc, index)
        const images = loc.images || []
        const firstImage = images.length > 0 ? images[0] : null
        const rating = loc.rating || 0
        const phone = loc.phone || ''
        const website = loc.website || ''
        const description = loc.description || ''
        const reviews = loc.reviews || []
        const price = loc.price || ''
        const distance = loc.distance !== undefined && loc.distance !== null ? loc.distance : null
        
        formatted += `
          <div class="location-item clickable-location" data-lat="${loc.lat}" data-lon="${loc.lon}" data-name="${loc.name}" data-image="${firstImage || ''}" data-loc-id="${locId}" data-message-id="${messageId}">
            <div class="location-header">
              <span class="location-name">
                ${loc.name}
              </span>
              <div class="location-meta">
                ${rating > 0 ? `<span class="location-rating">⭐ ${rating}</span>` : ''}
                ${price ? `<span class="location-price">💰 ${price}</span>` : ''}
                ${distance !== null ? `<span class="location-distance">📏 ${distance} km</span>` : ''}
              </div>
            </div>
            <div class="location-details">
              <span class="location-address">📍 ${loc.address || ''}</span>
              ${phone ? `<span class="location-phone">📞 ${phone}</span>` : ''}
              ${website ? `<a href="${website}" target="_blank" class="location-website">🌐 Website</a>` : ''}
              ${description ? `<p class="location-description">${description}</p>` : ''}
            </div>
            <div class="location-actions">
              <button class="route-to-location-btn" data-lat="${loc.lat}" data-lon="${loc.lon}" data-name="${loc.name}">
                🚗 Chỉ đường
              </button>
            </div>
            ${images.length > 0 ? `
              <div class="location-images">
                ${images.slice(0, 3).map((img, idx) => `
                  <img 
                    src="${img}" 
                    alt="${loc.name} ${idx + 1}" 
                    loading="lazy"
                    class="location-thumbnail"
                    data-index="${idx}"
                    onerror="this.onerror=null; this.src='https://via.placeholder.com/150x100?text=No+Image'; this.style.opacity='0.5';"
                    onload="console.log('✓ Loaded:', this.src)"
                  />
                `).join('')}
                ${images.length > 3 ? `<span class="more-images">+${images.length - 3}</span>` : ''}
              </div>
            ` : ''}
            ${firstImage ? `<div class="location-inline-preview" data-loc-id="${locId}">
              <div class="preview-gallery">
                ${images.map((img, idx) => `
                  <img 
                    src="${img}" 
                    alt="${loc.name} ${idx + 1}" 
                    loading="lazy"
                    class="preview-image ${idx === 0 ? 'active' : ''}"
                    onerror="this.onerror=null; this.src='https://via.placeholder.com/400x300?text=Image+Not+Available'; this.style.opacity='0.5';"
                    onload="console.log('✓ Loaded preview:', this.src)"
                  />
                `).join('')}
              </div>
              ${images.length > 1 ? `
                <div class="preview-dots">
                  ${images.map((_, idx) => `<span class="dot ${idx === 0 ? 'active' : ''}" data-index="${idx}"></span>`).join('')}
                </div>
              ` : ''}
            </div>` : ''}
            ${reviews.length > 0 ? `
              <div class="location-reviews">
                <h4 class="reviews-title">Đánh giá (${reviews.length})</h4>
                ${reviews.slice(0, 2).map(review => `
                  <div class="review-item">
                    <div class="review-header">
                      <span class="review-author">${review.author}</span>
                      <span class="review-rating">${'⭐'.repeat(review.rating || 5)}</span>
                    </div>
                    <p class="review-text">${review.text}</p>
                    <span class="review-time">${review.date || review.time || ''}</span>
                  </div>
                `).join('')}
                ${reviews.length > 2 ? `<span class="more-reviews">+${reviews.length - 2} đánh giá khác</span>` : ''}
              </div>
            ` : ''}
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
      // Retrieve session ID from localStorage
      const sessionId = localStorage.getItem('vietspot_session_id') || generateUUID()
      
      // Debug: Log what we're sending
      console.log('🔍 Sending to backend:', {
        message: userInput,
        session_id: sessionId,
        user_location: currentUserLocation
      })
      
      // Send message with session_id and current user location
      const response = await chatbotApi.sendMessage(userInput, sessionId, currentUserLocation)
      
      const formattedText = response.response || response.message || 'Xin lỗi, tôi không hiểu câu hỏi của bạn.'
      
      // Debug: Log places with images
      if (response.places && response.places.length > 0) {
        console.log('🖼️ Places with images:', response.places.map(p => ({
          name: p.name,
          images: p.images || [],
          imageCount: (p.images || []).length
        })))
      }
      
      // Check if this is an itinerary (support both 'itinerary' and 'is_itinerary' fields)
      const isItinerary = response.itinerary === true || response.is_itinerary === true
      console.log('📋 Is itinerary:', isItinerary, '| Response:', { 
        itinerary: response.itinerary, 
        is_itinerary: response.is_itinerary 
      })
      
      const botResponse = {
        id: messages.length + 2,
        text: formattedText,
        sender: 'bot',
        locations: response.places || [],
        canSave: isItinerary
      }
      setMessages(prev => [...prev, botResponse])
      
      if (response.places && response.places.length > 0) {
        const newMarkers = response.places.map((loc, index) => ({
          position: [loc.lon, loc.lat],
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
        `https://maps.track-asia.com/api/v2/place/textsearch/json?key=${TRACKASIA_API_KEY}&query=${encodeURIComponent(address)}`,
        {
          headers: {
            'Accept': 'application/json'
          }
        }
      )
      const data = await response.json()
      if (data && data.status === 'OK' && data.results && data.results.length > 0) {
        const location = data.results[0].geometry.location
        return {
          lat: location.lat,
          lon: location.lng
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

    // Show loading state
    const loadingMsg = 'Đang lấy vị trí của bạn...'
    console.log(loadingMsg)

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude, accuracy } = position.coords
        
        // Log detailed position info
        console.log('📍 Vị trí đã lấy:', {
          latitude,
          longitude,
          accuracy: `${Math.round(accuracy)} meters`,
          timestamp: new Date(position.timestamp).toLocaleString('vi-VN')
        })
        
        setUserLocation({ lat: latitude, lon: longitude, source: 'auto', accuracy })
        setManualLocation({ lat: latitude.toFixed(6), lon: longitude.toFixed(6) })

        setViewState({
          longitude: longitude,
          latitude: latitude,
          zoom: 15
        })
        
        setMarkers((prev) => {
          const otherMarkers = prev.filter((marker) => marker.type !== 'start')
          return [
            { position: [longitude, latitude], label: 'Vị trí hiện tại của bạn', type: 'start' },
            ...otherMarkers
          ]
        })

        // Show accuracy info
        const accuracyMsg = accuracy > 100 
          ? `⚠️ Vị trí có độ chính xác khoảng ${Math.round(accuracy)}m. Để chính xác hơn, hãy:\n- Bật GPS trên thiết bị\n- Sử dụng điện thoại thay vì máy tính\n- Cho phép truy cập vị trí chính xác trong cài đặt trình duyệt`
          : `✓ Đã lấy vị trí hiện tại của bạn! (Độ chính xác: ~${Math.round(accuracy)}m)`
        
        alert(accuracyMsg)
      },
      (error) => {
        console.error('Geolocation error:', error)
        let errorMsg = 'Không thể lấy vị trí. '
        
        switch(error.code) {
          case error.PERMISSION_DENIED:
            errorMsg += 'Bạn đã từ chối quyền truy cập vị trí. Vui lòng cho phép trong cài đặt trình duyệt.'
            break
          case error.POSITION_UNAVAILABLE:
            errorMsg += 'Không thể xác định vị trí. Hãy kiểm tra kết nối mạng và GPS.'
            break
          case error.TIMEOUT:
            errorMsg += 'Quá thời gian chờ. Vui lòng thử lại.'
            break
          default:
            errorMsg += 'Vui lòng nhập tọa độ thủ công.'
        }
        
        alert(errorMsg)
      },
      { 
        enableHighAccuracy: true,
        timeout: 10000, // 10 seconds timeout
        maximumAge: 0 // Don't use cached position
      }
    )
  }

  // Location sharing for chatbot
  const handleShareCurrentLocation = () => {
    if (!navigator.geolocation) {
      alert('Trình duyệt không hỗ trợ lấy vị trí tự động.')
      return
    }

    console.log('Đang lấy vị trí hiện tại để chia sẻ...')

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const { latitude, longitude, accuracy } = position.coords
        
        console.log('📍 Vị trí chia sẻ:', {
          latitude,
          longitude,
          accuracy: `${Math.round(accuracy)} meters`,
          timestamp: new Date(position.timestamp).toLocaleString('vi-VN')
        })
        
        setCurrentUserLocation({ latitude: latitude, longitude: longitude, accuracy: accuracy })
        setLocationInputMode('gps')
        
        // Add user location marker to map
        setMarkers((prev) => {
          const otherMarkers = prev.filter((marker) => marker.type !== 'user')
          return [
            { position: [longitude, latitude], label: 'Vị trí của bạn', type: 'user' },
            ...otherMarkers
          ]
        })
        
        // Center map on user location
        setViewState({
          longitude: longitude,
          latitude: latitude,
          zoom: 15
        })
        
        const accuracyMsg = accuracy > 100 
          ? `⚠️ Đã lấy vị trí (độ chính xác ~${Math.round(accuracy)}m). Để chính xác hơn:\n- Bật GPS\n- Sử dụng điện thoại\n- Cho phép vị trí chính xác trong trình duyệt`
          : `✓ Đã lấy vị trí hiện tại của bạn! (Độ chính xác: ~${Math.round(accuracy)}m)`
        
        alert(accuracyMsg)
      },
      (error) => {
        console.error('Geolocation error:', error)
        let errorMsg = 'Không thể lấy vị trí. '
        
        switch(error.code) {
          case error.PERMISSION_DENIED:
            errorMsg += 'Bạn đã từ chối quyền truy cập vị trí.'
            break
          case error.POSITION_UNAVAILABLE:
            errorMsg += 'Không thể xác định vị trí. Kiểm tra GPS/mạng.'
            break
          case error.TIMEOUT:
            errorMsg += 'Quá thời gian chờ. Thử lại.'
            break
          default:
            errorMsg += 'Vui lòng thử lại hoặc nhập địa chỉ.'
        }
        
        alert(errorMsg)
      },
      { 
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 0
      }
    )
  }

  const handleShareAddressLocation = async () => {
    if (!locationAddressInput.trim()) {
      alert('Vui lòng nhập địa chỉ')
      return
    }

    try {
      const coords = await geocodeAddress(locationAddressInput)
      setCurrentUserLocation({ latitude: coords.lat, longitude: coords.lon, address: locationAddressInput })
      setLocationInputMode('address')
      
      // Add user location marker to map
      setMarkers((prev) => {
        const otherMarkers = prev.filter((marker) => marker.type !== 'user')
        return [
          { position: [coords.lon, coords.lat], label: locationAddressInput, type: 'user' },
          ...otherMarkers
        ]
      })
      
      // Center map on user location
      setViewState({
        longitude: coords.lon,
        latitude: coords.lat,
        zoom: 15
      })
      
      alert('✓ Đã chuyển đổi địa chỉ sang tọa độ!')
    } catch (error) {
      alert('Không thể tìm thấy địa chỉ. Vui lòng thử lại.')
    }
  }

  const handleClearUserLocation = () => {
    setCurrentUserLocation(null)
    setLocationInputMode('none')
    setLocationAddressInput('')
    
    // Remove user location marker from map
    setMarkers((prev) => prev.filter((marker) => marker.type !== 'user'))
  }

  const buildRouteFromLocation = async (startLat, startLon, itinerary) => {
    if (!itinerary || !itinerary.places || itinerary.places.length === 0) {
      alert('Lịch trình chưa có danh sách địa điểm.')
      return
    }

    // Generate cache key based on start location and all waypoints
    const waypointsKey = JSON.stringify([
      [startLon, startLat],
      ...itinerary.places.map(p => [p.lon, p.lat])
    ])

    // Check if route is already cached
    if (routeCache[waypointsKey]) {
      console.log('✅ Using cached route')
      setRouteCoordinates(routeCache[waypointsKey].coordinates)
      setMarkers(routeCache[waypointsKey].markers)
      
      // Fit bounds
      const lats = routeCache[waypointsKey].coordinates.map(([, lat]) => lat)
      const lons = routeCache[waypointsKey].coordinates.map(([lon]) => lon)
      if (mapRef.current && lats.length > 0 && lons.length > 0) {
        mapRef.current.fitBounds([
          [Math.min(...lons), Math.min(...lats)],
          [Math.max(...lons), Math.max(...lats)]
        ], { padding: 40 })
      }
      return
    }

    try {
      const allPoints = [
        [startLon, startLat],
        ...itinerary.places.map((place) => [place.lon, place.lat])
      ]

      // Build routes for multiple waypoints using sequential requests
      const routeSegments = []
      
      for (let i = 0; i < allPoints.length - 1; i++) {
        const [originLon, originLat] = allPoints[i]
        const [destLon, destLat] = allPoints[i + 1]
        
        const url = `https://maps.track-asia.com/route/v2/directions/json?origin=${originLat},${originLon}&destination=${destLat},${destLon}&mode=driving&key=${TRACKASIA_API_KEY}`
        
        try {
          const response = await fetch(url, {
            signal: AbortSignal.timeout(30000)
          })

          if (response.ok) {
            const data = await response.json()
            if (data.status === 'OK' && data.routes && data.routes.length > 0) {
              const route = data.routes[0]
              const polyline = await import('@mapbox/polyline')
              const decoded = polyline.decode(route.overview_polyline.points)
              const coordinates = decoded.map(([lat, lon]) => [lon, lat])
              routeSegments.push(...coordinates)
            } else {
              // Fallback to straight line for this segment
              routeSegments.push([originLon, originLat], [destLon, destLat])
            }
          } else {
            // Fallback to straight line for this segment
            routeSegments.push([originLon, originLat], [destLon, destLat])
          }
        } catch (segmentError) {
          console.warn(`Failed to get route for segment ${i}:`, segmentError)
          // Fallback to straight line for this segment
          routeSegments.push([originLon, originLat], [destLon, destLat])
        }
      }

      const newMarkers = [
        { position: [startLon, startLat], label: 'Điểm xuất phát của bạn', type: 'start' },
        ...itinerary.places.map((place, index) => ({
          position: [place.lon, place.lat],
          label: place.name,
          data: place,
          type: 'default',
          locId: buildLocationId(place, index)
        }))
      ]

      // Cache the route
      setRouteCache(prev => ({
        ...prev,
        [waypointsKey]: {
          coordinates: routeSegments,
          markers: newMarkers,
          timestamp: Date.now()
        }
      }))

      setRouteCoordinates(routeSegments)
      setMarkers(newMarkers)

      // Fit bounds
      const lats = routeSegments.map(([, lat]) => lat)
      const lons = routeSegments.map(([lon]) => lon)
      if (mapRef.current && lats.length > 0 && lons.length > 0) {
        mapRef.current.fitBounds([
          [Math.min(...lons), Math.min(...lats)],
          [Math.max(...lons), Math.max(...lats)]
        ], { padding: 40 })
      }
    } catch (error) {
      console.error('Error building route:', error)
      // Fallback to straight lines on error
      const allPoints = [
        [startLon, startLat],
        ...itinerary.places.map((place) => [place.lon, place.lat])
      ]
      setRouteCoordinates(allPoints)
      setMarkers([
        { position: [startLon, startLat], label: 'Điểm xuất phát của bạn', type: 'start' },
        ...itinerary.places.map((place, index) => ({
          position: [place.lon, place.lat],
          label: place.name,
          data: place,
          type: 'default',
          locId: buildLocationId(place, index)
        }))
      ])
    }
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

      if (inputMode === 'address') {
        if (!manualAddress.trim()) {
          alert('Vui lòng nhập địa chỉ.')
          setIsRouting(false)
          return
        }
        const coords = await geocodeAddress(manualAddress)
        startLat = coords.lat
        startLon = coords.lon
        setManualLocation({ lat: startLat.toFixed(6), lon: startLon.toFixed(6) })
      } else {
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

  const handleSaveItinerary = async (title, content, places) => {
    try {
      setIsLoading(true)
      const sessionId = localStorage.getItem('vietspot_session_id') || generateUUID()
      
      console.log('💾 Đang lưu lịch trình:', {
        title,
        content: content?.substring(0, 100) + '...',
        places: places?.length || 0,
        sessionId
      })
      
      const result = await chatbotApi.saveItinerary(title, content, places, sessionId)
      
      console.log('✅ Backend response:', result)
      
      // Show success message
      const successMessage = {
        id: messages.length + 1,
        text: `✅ Đã lưu lịch trình "<strong>${title}</strong>" thành công! Bạn có thể xem lại trong tab "Lịch trình đã lưu".`,
        sender: 'bot'
      }
      setMessages(prev => [...prev, successMessage])
      
      await loadItineraries()
      
      console.log('✅ Lưu lịch trình thành công!')
    } catch (error) {
      console.error('❌ Error saving itinerary:', error)
      
      // Detailed error message
      let errorMsg = '❌ Xin lỗi, không thể lưu lịch trình. '
      
      if (error.message.includes('Failed to fetch')) {
        errorMsg += 'Không thể kết nối đến server. Vui lòng kiểm tra xem backend đang chạy chưa.'
      } else if (error.message.includes('500')) {
        errorMsg += 'Lỗi server. Vui lòng kiểm tra logs backend.'
      } else if (error.message.includes('400')) {
        errorMsg += 'Dữ liệu không hợp lệ. Vui lòng thử lại.'
      } else {
        errorMsg += `Lỗi: ${error.message}`
      }
      
      // Show error message
      const errorMessage = {
        id: messages.length + 1,
        text: errorMsg,
        sender: 'bot'
      }
      setMessages(prev => [...prev, errorMessage])
    } finally {
      setIsLoading(false)
    }
  }

  const handleDeleteItinerary = async (itineraryId) => {
    if (!confirm('Bạn có chắc muốn xóa lịch trình này?')) return

    try {
      setIsLoading(true)
      const sessionId = localStorage.getItem('vietspot_session_id') || generateUUID()
      await chatbotApi.deleteItinerary(itineraryId, sessionId)
      alert('Đã xóa lịch trình!')
      await loadItineraries()
    } catch (error) {
      console.error('Error deleting itinerary:', error)
      alert('Xin lỗi, không thể xóa lịch trình.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleViewItinerary = (itinerary) => {
    setSelectedItinerary(itinerary)
    setRouteCoordinates([])
    setManualLocation({ lat: '', lon: '' })
    setManualAddress('')
    setInputMode('coordinates')

    if (itinerary.places && itinerary.places.length > 0) {
      const newMarkers = itinerary.places.map((loc, index) => ({
        position: [loc.lon, loc.lat],
        label: loc.name,
        data: loc,
        type: 'default',
        locId: buildLocationId(loc, index)
      }))
      setMarkers(newMarkers)
      setViewState({
        longitude: itinerary.places[0].lon,
        latitude: itinerary.places[0].lat,
        zoom: 13
      })
    }
  }

  const handleCloseItinerary = () => {
    setSelectedItinerary(null)
  }

  const routeLayer = {
    id: 'route',
    type: 'line',
    paint: {
      'line-color': '#da251d',
      'line-width': 6,
      'line-opacity': 1
    }
  }

  return (
    <>
    <div className="app-container">
      <div className="bottom-section">
        <div className="right-side">
          <Map
            ref={mapRef}
            {...viewState}
            onMove={evt => setViewState(evt.viewState)}
            style={{width: '100%', height: '100%'}}
            mapStyle={`https://maps.track-asia.com/styles/v2/streets.json?key=${TRACKASIA_API_KEY}`}
          >
            {routeCoordinates.length > 1 && (
              <Source
                id="route-source"
                type="geojson"
                data={{
                  type: 'Feature',
                  geometry: {
                    type: 'LineString',
                    coordinates: routeCoordinates
                  }
                }}
              >
                <Layer {...routeLayer} />
              </Source>
            )}
            
            {markers.filter((marker) => {
              if (!Array.isArray(marker.position) || marker.position.length !== 2) {
                return false
              }
              const [lon, lat] = marker.position
              return Number.isFinite(lat) && Number.isFinite(lon)
            }).map((marker, index) => {
              const isSelected = marker.locId && selectedLocationId && marker.locId === selectedLocationId
              const isStart = marker.type === 'start'
              const isUser = marker.type === 'user'
              
              return (
                <Marker
                  key={index}
                  longitude={marker.position[0]}
                  latitude={marker.position[1]}
                  anchor="bottom"
                  onClick={(e) => {
                    e.originalEvent.stopPropagation()
                    setSelectedMarker(marker)
                  }}
                >
                  <div
                    style={{
                      width: isSelected ? '32px' : '25px',
                      height: isSelected ? '52px' : '41px',
                      cursor: 'pointer',
                      fontSize: isSelected ? '32px' : '25px',
                      filter: isUser
                        ? 'hue-rotate(120deg) saturate(2.5) brightness(1.2)'
                        : isStart
                          ? 'hue-rotate(240deg) saturate(2.5) brightness(0.9)'
                          : isSelected
                            ? 'hue-rotate(0deg) saturate(3) brightness(1.1)'
                            : 'none',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    📍
                  </div>
                </Marker>
              )
            })}
            
            {selectedMarker && (
              <Popup
                longitude={selectedMarker.position[0]}
                latitude={selectedMarker.position[1]}
                anchor="top"
                onClose={() => setSelectedMarker(null)}
              >
                <div>{selectedMarker.label}</div>
              </Popup>
            )}
          </Map>
        </div>

        <div className="side-panel">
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

        <div className="tab-content">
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
                const messageId = locationElement.dataset.messageId ? parseInt(locationElement.dataset.messageId) : null

                if (lat && lon) {
                  handleLocationClick(lat, lon, name, imageUrl, locId, messageId)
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
                        __html: message.sender === 'bot' ? formatResponseWithLocations(message.text, message.locations, message.id) : message.text 
                      }}
                    />
                  </div>
                ))}
                  {shouldShowSaveButton && (
                    <div className="message bot">
                      <div className="save-itinerary-container">
                        <p className="save-itinerary-hint">
                          ✨ Đây là một lịch trình du lịch. Bạn có muốn lưu lại không?
                        </p>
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

              {/* Location sharing UI */}
              <div className="location-sharing-section">
                <div className="location-status">
                  {currentUserLocation ? (
                    <div className="location-shared">
                      <span className="location-icon">📍</span>
                      <span className="location-text">
                        {locationInputMode === 'gps' 
                          ? `GPS: ${currentUserLocation.latitude.toFixed(6)}, ${currentUserLocation.longitude.toFixed(6)}`
                          : `Địa chỉ: ${currentUserLocation.address || 'Đã chuyển đổi'}`
                        }
                      </span>
                      <button 
                        type="button"
                        className="clear-location-btn"
                        onClick={handleClearUserLocation}
                        title="Xóa vị trí"
                      >
                        ✕
                      </button>
                    </div>
                  ) : (
                    <div className="location-controls">
                      <button 
                        type="button"
                        className="share-location-btn"
                        onClick={handleShareCurrentLocation}
                        title="Chia sẻ vị trí GPS hiện tại"
                      >
                        Lấy vị trí hiện tại
                      </button>
                      <div className="address-input-group">
                        <input
                          type="text"
                          className="address-input"
                          placeholder="Nhập địa chỉ..."
                          value={locationAddressInput}
                          onChange={(e) => setLocationAddressInput(e.target.value)}
                        />
                        <button 
                          type="button"
                          className="geocode-btn"
                          onClick={handleShareAddressLocation}
                          disabled={!locationAddressInput.trim()}
                        >
                          Xác định
                        </button>
                      </div>
                    </div>
                  )}
                </div>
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
                      {selectedItinerary.places.map((place, index) => {
                        const locId = buildLocationId(place, index)
                        return (
                          <tr 
                            key={place.id || `${place.name}-${index}`} 
                            className="place-row"
                            onClick={() => {
                              if (place.lat && place.lon) {
                                handleLocationClick(place.lat, place.lon, place.name, place.image_url, locId)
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
                        )
                      })}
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
