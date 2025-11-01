/**
 * Componente de mapa de ubicaciones geográficas
 * Utiliza Leaflet para mostrar ubicaciones de DIVIPOLA
 */

class LocationMap {
    constructor(containerId, options = {}) {
        this.containerId = containerId;
        this.options = {
            height: options.height || '400px',
            showControls: options.showControls !== false,
            showUserLocation: options.showUserLocation !== false,
            showHierarchy: options.showHierarchy !== false,
            ...options
        };
        this.map = null;
        this.markers = [];
        this.userLocation = null;
    }

    async init() {
        try {
            // Crear contenedor del mapa
            this.createMapContainer();
            
            // Cargar datos del usuario y ubicaciones
            await this.loadUserLocation();
            await this.loadMapData();
            
            // Inicializar mapa
            this.initMap();
            
            // Cargar marcadores
            this.loadMarkers();
            
            return true;
        } catch (error) {
            console.error('Error inicializando mapa:', error);
            this.showError('Error al cargar el mapa de ubicaciones');
            return false;
        }
    }

    createMapContainer() {
        const container = document.getElementById(this.containerId);
        if (!container) {
            throw new Error(`Contenedor ${this.containerId} no encontrado`);
        }

        container.innerHTML = `
            <div class="location-map-wrapper">
                ${this.options.showControls ? this.createControlsHTML() : ''}
                <div id="${this.containerId}-map" style="height: ${this.options.height}; width: 100%;"></div>
                ${this.options.showHierarchy ? this.createHierarchyHTML() : ''}
            </div>
        `;
    }

    createControlsHTML() {
        return `
            <div class="map-controls mb-2">
                <div class="row">
                    <div class="col-md-6">
                        <div class="input-group input-group-sm">
                            <input type="text" class="form-control" id="${this.containerId}-search" 
                                   placeholder="Buscar ubicación...">
                            <button class="btn btn-outline-secondary" type="button" onclick="this.searchLocation()">
                                <i class="fas fa-search"></i>
                            </button>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="btn-group btn-group-sm" role="group">
                            <button type="button" class="btn btn-outline-primary" onclick="this.centerOnUser()">
                                <i class="fas fa-crosshairs"></i> Mi Ubicación
                            </button>
                            <button type="button" class="btn btn-outline-secondary" onclick="this.resetView()">
                                <i class="fas fa-expand"></i> Vista General
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    createHierarchyHTML() {
        return `
            <div class="location-hierarchy mt-2">
                <div class="card">
                    <div class="card-header">
                        <h6 class="mb-0">Jerarquía de Ubicación</h6>
                    </div>
                    <div class="card-body" id="${this.containerId}-hierarchy">
                        <p class="text-muted">Seleccione una ubicación en el mapa</p>
                    </div>
                </div>
            </div>
        `;
    }

    async loadUserLocation() {
        try {
            const response = await APIClient.get('/location/user-location');
            if (response.success) {
                this.userLocation = response.data.location;
            }
        } catch (error) {
            console.warn('No se pudo cargar la ubicación del usuario:', error);
        }
    }

    async loadMapData() {
        try {
            const response = await APIClient.get('/location/map-data');
            if (response.success) {
                this.mapData = response.data;
            } else {
                throw new Error(response.message || 'Error al cargar datos del mapa');
            }
        } catch (error) {
            console.error('Error cargando datos del mapa:', error);
            throw error;
        }
    }

    initMap() {
        const mapElement = document.getElementById(`${this.containerId}-map`);
        
        // Inicializar mapa Leaflet
        this.map = L.map(mapElement).setView([
            this.mapData.center.lat,
            this.mapData.center.lng
        ], this.mapData.zoom);

        // Agregar capa de tiles
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors'
        }).addTo(this.map);

        // Configurar eventos del mapa
        this.map.on('click', (e) => {
            this.onMapClick(e);
        });
    }

    loadMarkers() {
        // Limpiar marcadores existentes
        this.clearMarkers();

        // Agregar marcadores para cada ubicación
        this.mapData.locations.forEach(location => {
            this.addLocationMarker(location);
        });

        // Agregar marcador especial para ubicación del usuario
        if (this.userLocation && this.userLocation.latitud && this.userLocation.longitud) {
            this.addUserLocationMarker(this.userLocation);
        }

        // Ajustar vista para mostrar todos los marcadores
        if (this.markers.length > 0) {
            const group = new L.featureGroup(this.markers);
            this.map.fitBounds(group.getBounds().pad(0.1));
        }
    }

    addLocationMarker(location) {
        const icon = this.getLocationIcon(location.tipo);
        
        const marker = L.marker([location.lat, location.lng], { icon })
            .addTo(this.map)
            .bindPopup(this.createLocationPopup(location))
            .on('click', () => {
                this.onLocationClick(location);
            });

        this.markers.push(marker);
        return marker;
    }

    addUserLocationMarker(location) {
        if (!location.latitud || !location.longitud) return;

        const icon = L.divIcon({
            className: 'user-location-marker',
            html: '<i class="fas fa-user-circle text-primary"></i>',
            iconSize: [20, 20],
            iconAnchor: [10, 10]
        });

        const marker = L.marker([location.latitud, location.longitud], { icon })
            .addTo(this.map)
            .bindPopup(`
                <div class="location-popup">
                    <h6><i class="fas fa-user"></i> Mi Ubicación</h6>
                    <p><strong>${location.nombre_completo}</strong></p>
                    <p class="text-muted">${location.tipo} - ${location.jerarquia}</p>
                    ${location.total_votantes_registrados ? 
                        `<p><i class="fas fa-users"></i> ${location.total_votantes_registrados} votantes</p>` : ''}
                </div>
            `);

        this.markers.push(marker);
        return marker;
    }

    getLocationIcon(tipo) {
        const icons = {
            'departamento': {
                icon: 'fas fa-map-marked-alt',
                color: 'red',
                size: [25, 25]
            },
            'municipio': {
                icon: 'fas fa-city',
                color: 'blue',
                size: [20, 20]
            },
            'puesto': {
                icon: 'fas fa-building',
                color: 'green',
                size: [15, 15]
            },
            'mesa': {
                icon: 'fas fa-table',
                color: 'orange',
                size: [12, 12]
            }
        };

        const config = icons[tipo] || icons['municipio'];
        
        return L.divIcon({
            className: 'location-marker',
            html: `<i class="${config.icon}" style="color: ${config.color}; font-size: 14px;"></i>`,
            iconSize: config.size,
            iconAnchor: [config.size[0]/2, config.size[1]/2]
        });
    }

    createLocationPopup(location) {
        return `
            <div class="location-popup">
                <h6><i class="fas fa-map-marker-alt"></i> ${location.nombre}</h6>
                <p class="text-muted">${location.tipo.toUpperCase()}</p>
                <p><strong>Código:</strong> ${location.jerarquia}</p>
                ${location.total_votantes ? 
                    `<p><i class="fas fa-users"></i> ${location.total_votantes.toLocaleString()} votantes</p>` : ''}
                <div class="mt-2">
                    <button class="btn btn-sm btn-primary" onclick="locationMap.showLocationDetails(${location.id})">
                        Ver Detalles
                    </button>
                </div>
            </div>
        `;
    }

    onLocationClick(location) {
        console.log('Ubicación seleccionada:', location);
        
        // Actualizar jerarquía si está habilitada
        if (this.options.showHierarchy) {
            this.updateHierarchy(location);
        }

        // Emitir evento personalizado
        const event = new CustomEvent('locationSelected', {
            detail: { location }
        });
        document.dispatchEvent(event);
    }

    onMapClick(e) {
        console.log('Clic en mapa:', e.latlng);
    }

    async updateHierarchy(location) {
        try {
            const response = await APIClient.get(`/location/hierarchy/${location.id}`);
            if (response.success) {
                const hierarchyContainer = document.getElementById(`${this.containerId}-hierarchy`);
                hierarchyContainer.innerHTML = this.createHierarchyHTML(response.data);
            }
        } catch (error) {
            console.error('Error cargando jerarquía:', error);
        }
    }

    createHierarchyHTML(hierarchy) {
        if (!hierarchy || hierarchy.length === 0) {
            return '<p class="text-muted">No hay datos de jerarquía</p>';
        }

        let html = '<nav aria-label="breadcrumb"><ol class="breadcrumb">';
        
        hierarchy.forEach((level, index) => {
            const isLast = index === hierarchy.length - 1;
            html += `
                <li class="breadcrumb-item ${isLast ? 'active' : ''}">
                    ${isLast ? level.nombre_completo : 
                        `<a href="#" onclick="locationMap.focusOnLocation(${level.id})">${level.nombre_completo}</a>`}
                    <small class="text-muted d-block">${level.tipo}</small>
                </li>
            `;
        });
        
        html += '</ol></nav>';
        return html;
    }

    async searchLocation() {
        const searchInput = document.getElementById(`${this.containerId}-search`);
        const query = searchInput.value.trim();
        
        if (query.length < 2) {
            Utils.showAlert('Ingrese al menos 2 caracteres para buscar', 'warning');
            return;
        }

        try {
            const response = await APIClient.get(`/location/search?q=${encodeURIComponent(query)}&limit=10`);
            if (response.success && response.data.length > 0) {
                this.showSearchResults(response.data);
            } else {
                Utils.showAlert('No se encontraron ubicaciones', 'info');
            }
        } catch (error) {
            Utils.showAlert('Error en la búsqueda: ' + error.message, 'danger');
        }
    }

    showSearchResults(results) {
        // Crear modal con resultados de búsqueda
        const modalHTML = `
            <div class="modal fade" id="searchResultsModal" tabindex="-1">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Resultados de Búsqueda</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <div class="list-group">
                                ${results.map(location => `
                                    <a href="#" class="list-group-item list-group-item-action" 
                                       onclick="locationMap.focusOnSearchResult(${location.id}, ${location.latitud}, ${location.longitud}); bootstrap.Modal.getInstance(document.getElementById('searchResultsModal')).hide();">
                                        <div class="d-flex w-100 justify-content-between">
                                            <h6 class="mb-1">${location.nombre_completo}</h6>
                                            <small class="text-muted">${location.tipo}</small>
                                        </div>
                                        <p class="mb-1 text-muted">${location.jerarquia}</p>
                                    </a>
                                `).join('')}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Agregar modal al DOM si no existe
        let modal = document.getElementById('searchResultsModal');
        if (modal) {
            modal.remove();
        }
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        new bootstrap.Modal(document.getElementById('searchResultsModal')).show();
    }

    focusOnSearchResult(locationId, lat, lng) {
        if (lat && lng) {
            this.map.setView([lat, lng], 12);
            
            // Resaltar el marcador si existe
            const marker = this.markers.find(m => 
                Math.abs(m.getLatLng().lat - lat) < 0.001 && 
                Math.abs(m.getLatLng().lng - lng) < 0.001
            );
            
            if (marker) {
                marker.openPopup();
            }
        }
    }

    centerOnUser() {
        if (this.userLocation && this.userLocation.latitud && this.userLocation.longitud) {
            this.map.setView([this.userLocation.latitud, this.userLocation.longitud], 12);
        } else {
            Utils.showAlert('No se encontró ubicación del usuario', 'warning');
        }
    }

    resetView() {
        if (this.markers.length > 0) {
            const group = new L.featureGroup(this.markers);
            this.map.fitBounds(group.getBounds().pad(0.1));
        } else {
            this.map.setView([this.mapData.center.lat, this.mapData.center.lng], this.mapData.zoom);
        }
    }

    clearMarkers() {
        this.markers.forEach(marker => {
            this.map.removeLayer(marker);
        });
        this.markers = [];
    }

    showError(message) {
        const container = document.getElementById(this.containerId);
        container.innerHTML = `
            <div class="alert alert-danger">
                <i class="fas fa-exclamation-triangle"></i> ${message}
            </div>
        `;
    }

    async showLocationDetails(locationId) {
        try {
            const response = await APIClient.get(`/location/hierarchy/${locationId}`);
            if (response.success) {
                // Mostrar detalles en modal
                this.showLocationDetailsModal(response.data);
            }
        } catch (error) {
            Utils.showAlert('Error al cargar detalles: ' + error.message, 'danger');
        }
    }

    showLocationDetailsModal(hierarchy) {
        const location = hierarchy[hierarchy.length - 1];
        
        const modalHTML = `
            <div class="modal fade" id="locationDetailsModal" tabindex="-1">
                <div class="modal-dialog">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Detalles de Ubicación</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <h6>${location.nombre_completo}</h6>
                            <p class="text-muted">${location.tipo.toUpperCase()}</p>
                            
                            <div class="row">
                                <div class="col-md-6">
                                    <strong>Código:</strong> ${location.jerarquia}
                                </div>
                                <div class="col-md-6">
                                    <strong>Coordenadas:</strong> ${location.latitud}, ${location.longitud}
                                </div>
                            </div>
                            
                            <hr>
                            <h6>Jerarquía:</h6>
                            ${this.createHierarchyHTML(hierarchy)}
                        </div>
                    </div>
                </div>
            </div>
        `;

        // Agregar modal al DOM
        let modal = document.getElementById('locationDetailsModal');
        if (modal) {
            modal.remove();
        }
        
        document.body.insertAdjacentHTML('beforeend', modalHTML);
        new bootstrap.Modal(document.getElementById('locationDetailsModal')).show();
    }

    destroy() {
        if (this.map) {
            this.map.remove();
            this.map = null;
        }
        this.markers = [];
    }
}

// Variable global para acceso desde HTML
let locationMap = null;