// JavaScript principal del Sistema Electoral

// Configuración global
const API_BASE_URL = '/api';

// Utilidades generales
class Utils {
    static showAlert(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.querySelector('.container');
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
    
    static formatNumber(num) {
        return new Intl.NumberFormat('es-ES').format(num);
    }
    
    static formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString('es-ES', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }
}

// Manejo de formularios
class FormHandler {
    static setupImagePreview(inputId, previewId) {
        const input = document.getElementById(inputId);
        const preview = document.getElementById(previewId);
        
        if (input && preview) {
            input.addEventListener('change', function(e) {
                const file = e.target.files[0];
                if (file) {
                    const reader = new FileReader();
                    reader.onload = function(e) {
                        preview.innerHTML = `<img src="${e.target.result}" alt="Preview">`;
                    };
                    reader.readAsDataURL(file);
                }
            });
        }
    }
    
    static validateVoteTotals(formData) {
        const totalVotantes = parseInt(formData.total_votantes) || 0;
        const totalVotos = parseInt(formData.total_votos) || 0;
        const votosNulos = parseInt(formData.votos_nulos) || 0;
        const votosNoMarcados = parseInt(formData.votos_no_marcados) || 0;
        
        // Validar que total votos no exceda total votantes
        if (totalVotos > totalVotantes) {
            return {
                valid: false,
                message: 'El total de votos no puede exceder el total de votantes'
            };
        }
        
        // Calcular suma de votos por partidos
        let sumaPartidos = 0;
        const partidosInputs = document.querySelectorAll('[name^="partido_"]');
        partidosInputs.forEach(input => {
            sumaPartidos += parseInt(input.value) || 0;
        });
        
        // Validar que la suma coincida
        const sumaTotal = sumaPartidos + votosNulos + votosNoMarcados;
        if (sumaTotal !== totalVotos) {
            return {
                valid: false,
                message: `La suma de votos (${sumaTotal}) no coincide con el total declarado (${totalVotos})`
            };
        }
        
        return { valid: true };
    }
}

// API Client
class APIClient {
    static async request(endpoint, options = {}) {
        const token = localStorage.getItem('access_token');
        
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
                ...(token && { 'Authorization': `Bearer ${token}` })
            }
        };
        
        const config = { ...defaultOptions, ...options };
        
        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, config);
            
            if (response.status === 401) {
                // Token expirado, redirigir a login
                window.location.href = '/login';
                return;
            }
            
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.message || 'Error en la petición');
            }
            
            return data;
        } catch (error) {
            Utils.showAlert(error.message, 'danger');
            throw error;
        }
    }
    
    static async get(endpoint) {
        return this.request(endpoint);
    }
    
    static async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    static async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
    
    static async delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }
}

// Inicialización cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', function() {
    // Configurar tooltips de Bootstrap
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Configurar validación en tiempo real para formularios de votos
    const voteInputs = document.querySelectorAll('input[type="number"][name*="voto"]');
    voteInputs.forEach(input => {
        input.addEventListener('input', function() {
            // Validación en tiempo real
            const form = this.closest('form');
            if (form) {
                const formData = new FormData(form);
                const validation = FormHandler.validateVoteTotals(Object.fromEntries(formData));
                
                const errorDiv = form.querySelector('.validation-errors');
                if (errorDiv) {
                    if (!validation.valid) {
                        errorDiv.innerHTML = `<div class="alert alert-warning">${validation.message}</div>`;
                    } else {
                        errorDiv.innerHTML = '';
                    }
                }
            }
        });
    });
});

// Exportar para uso global
window.Utils = Utils;
window.FormHandler = FormHandler;
window.APIClient = APIClient;