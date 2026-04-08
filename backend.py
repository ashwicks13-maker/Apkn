# app.py (tamamen güncellenmiş)
from flask import Flask, render_template, request, jsonify, send_from_directory
import requests
import json
import os
import re
import time
import secrets
from functools import wraps
from datetime import timedelta

app = Flask(__name__)

# Render için gerekli ayarlar
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['SESSION_COOKIE_SECURE'] = True if os.environ.get('RENDER') else False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=2)

# Yeni API base URL
API_BASE = "https://botapi-ucab.onrender.com"

# Rate limiting için
rate_limit_storage = {}
RATE_LIMIT = 30
RATE_LIMIT_WINDOW = 60

def rate_limit(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
        current_time = time.time()
        
        if client_ip not in rate_limit_storage:
            rate_limit_storage[client_ip] = []
        
        rate_limit_storage[client_ip] = [
            req_time for req_time in rate_limit_storage[client_ip]
            if current_time - req_time < RATE_LIMIT_WINDOW
        ]
        
        if len(rate_limit_storage[client_ip]) >= RATE_LIMIT:
            return jsonify({
                'success': False,
                'message': 'Çok fazla istek gönderdiniz. Lütfen 1 dakika bekleyin.'
            }), 429
        
        rate_limit_storage[client_ip].append(current_time)
        return f(*args, **kwargs)
    return decorated_function

def validate_tc(tc):
    if not tc or not tc.isdigit():
        return False
    if len(tc) != 11:
        return False
    if tc[0] == '0':
        return False
    try:
        digits = [int(d) for d in tc]
        odd_sum = digits[0] + digits[2] + digits[4] + digits[6] + digits[8]
        even_sum = digits[1] + digits[3] + digits[5] + digits[7]
        check1 = (odd_sum * 7 - even_sum) % 10
        if digits[9] != check1:
            return False
        check2 = sum(digits[:10]) % 10
        if digits[10] != check2:
            return False
        return True
    except:
        return False

def validate_gsm(gsm):
    if not gsm:
        return False
    gsm_clean = re.sub(r'\D', '', str(gsm))
    if len(gsm_clean) == 10:
        gsm_clean = '0' + gsm_clean
    if len(gsm_clean) != 11:
        return False
    if not gsm_clean.startswith('05'):
        return False
    return gsm_clean

def sanitize_input(value):
    if not value:
        return ''
    value = str(value).strip()
    value = re.sub(r'[<>]', '', value)
    value = re.sub(r'[^a-zA-Z0-9ğüşıöçĞÜŞİÖÇ\s\-]', '', value)
    return value.upper()

def validate_ad_soyad(name):
    if not name:
        return False
    name = str(name).strip()
    if len(name) < 2 or len(name) > 50:
        return False
    if not re.match(r'^[a-zA-ZğüşıöçĞÜŞİÖÇ\s]+$', name):
        return False
    return True

def safe_request(url, params, timeout=30):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
        'Accept': 'application/json',
        'Accept-Language': 'tr-TR,tr;q=0.9'
    }
    try:
        response = requests.get(url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.Timeout:
        return {'success': False, 'message': 'Bağlantı zaman aşımı (30 saniye)'}
    except:
        return {'success': False, 'message': 'Bağlantı hatası'}

# API yanıtını standart formata çevir (results anahtarı olsun)
def format_response(data):
    if data.get('success') and data.get('records'):
        return {'success': True, 'results': data['records'], 'count': len(data['records'])}
    elif data.get('success') and data.get('total_records'):
        return {'success': True, 'results': data.get('records', []), 'count': data.get('total_records', 0)}
    elif data.get('success') and data.get('result'):
        return {'success': True, 'results': data['result'], 'count': 1}
    else:
        return {'success': False, 'message': data.get('message', 'Sonuç bulunamadı'), 'results': []}

# ==================== ANA SAYFA ====================
@app.route('/')
@rate_limit
def index():
    return render_template('index.html')

# ==================== SEO DOSTU ROUTE'LAR (GÜNCELLENDİ) ====================
@app.route('/ad-soyad-sorgu')
@rate_limit
def ad_soyad_sorgu():
    return render_template('query.html', sorgu_tip='adsoyad')

@app.route('/tc-sorgu')
@rate_limit
def tc_sorgu():
    return render_template('query.html', sorgu_tip='tc')

@app.route('/ise-giris-sorgu')
@rate_limit
def ise_giris_sorgu():
    return render_template('query.html', sorgu_tip='isegiris')

@app.route('/ikametgah-sorgu')
@rate_limit
def ikametgah_sorgu():
    return render_template('query.html', sorgu_tip='ikametgah')

@app.route('/aile-birey-sorgu')
@rate_limit
def aile_birey_sorgu():
    return render_template('query.html', sorgu_tip='ailebirey')

@app.route('/medeni-durum-sorgu')
@rate_limit
def medeni_durum_sorgu():
    return render_template('query.html', sorgu_tip='medenicinsiyet')

@app.route('/gsm-sorgu')
@rate_limit
def gsm_sorgu():
    return render_template('query.html', sorgu_tip='gsm')

@app.route('/aile-sorgu')
@rate_limit
def aile_sorgu():
    return render_template('query.html', sorgu_tip='aile')

@app.route('/sulale-sorgu')
@rate_limit
def sulale_sorgu():
    return render_template('query.html', sorgu_tip='sulale')

@app.route('/hane-sorgu')
@rate_limit
def hane_sorgu():
    return render_template('query.html', sorgu_tip='hane')

@app.route('/isyeri-sorgu')
@rate_limit
def isyeri_sorgu():
    return render_template('query.html', sorgu_tip='isyeri')

# ==================== API ENDPOINT'LERİ ====================
@app.route('/api/adsoyad')
@rate_limit
def api_adsoyad():
    ad = request.args.get('ad', '').strip().upper()
    soyad = request.args.get('soyad', '').strip().upper()
    
    if not ad or not soyad:
        return jsonify({'success': False, 'message': 'Ad ve soyad zorunludur', 'results': []})
    if not validate_ad_soyad(ad) or not validate_ad_soyad(soyad):
        return jsonify({'success': False, 'message': 'Geçersiz ad/soyad', 'results': []})
    
    ad = sanitize_input(ad)
    soyad = sanitize_input(soyad)
    
    data = safe_request(f"{API_BASE}/query", {'name': ad, 'surname': soyad})
    return jsonify(format_response(data))

@app.route('/api/tc')
@rate_limit
def api_tc():
    tc = request.args.get('tc', '').strip()
    
    if not tc:
        return jsonify({'success': False, 'message': 'TC zorunludur', 'results': []})
    if not validate_tc(tc):
        return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
    
    data = safe_request(f"{API_BASE}/tc", {'tc': tc})
    return jsonify(format_response(data))

@app.route('/api/isegiris')
@rate_limit
def api_isegiris():
    ad = request.args.get('ad', '').strip().upper()
    soyad = request.args.get('soyad', '').strip().upper()
    tc = request.args.get('tc', '').strip()
    
    if tc:
        if not validate_tc(tc):
            return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
        data = safe_request(f"{API_BASE}/tc-isegiris", {'tc': tc})
    else:
        if not ad or not soyad:
            return jsonify({'success': False, 'message': 'Ad ve soyad veya TC zorunludur', 'results': []})
        if not validate_ad_soyad(ad) or not validate_ad_soyad(soyad):
            return jsonify({'success': False, 'message': 'Geçersiz ad/soyad', 'results': []})
        ad = sanitize_input(ad)
        soyad = sanitize_input(soyad)
        data = safe_request(f"{API_BASE}/isegiris", {'name': ad, 'surname': soyad})
    
    return jsonify(format_response(data))

@app.route('/api/ikametgah')
@rate_limit
def api_ikametgah():
    ad = request.args.get('ad', '').strip().upper()
    soyad = request.args.get('soyad', '').strip().upper()
    tc = request.args.get('tc', '').strip()
    
    if tc:
        if not validate_tc(tc):
            return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
        data = safe_request(f"{API_BASE}/tc-ikametgah", {'tc': tc})
    else:
        if not ad or not soyad:
            return jsonify({'success': False, 'message': 'Ad ve soyad veya TC zorunludur', 'results': []})
        if not validate_ad_soyad(ad) or not validate_ad_soyad(soyad):
            return jsonify({'success': False, 'message': 'Geçersiz ad/soyad', 'results': []})
        ad = sanitize_input(ad)
        soyad = sanitize_input(soyad)
        data = safe_request(f"{API_BASE}/ikametgah", {'name': ad, 'surname': soyad})
    
    return jsonify(format_response(data))

@app.route('/api/ailebirey')
@rate_limit
def api_ailebirey():
    ad = request.args.get('ad', '').strip().upper()
    soyad = request.args.get('soyad', '').strip().upper()
    tc = request.args.get('tc', '').strip()
    
    if tc:
        if not validate_tc(tc):
            return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
        data = safe_request(f"{API_BASE}/tc-ailebirey", {'tc': tc})
    else:
        if not ad or not soyad:
            return jsonify({'success': False, 'message': 'Ad ve soyad veya TC zorunludur', 'results': []})
        if not validate_ad_soyad(ad) or not validate_ad_soyad(soyad):
            return jsonify({'success': False, 'message': 'Geçersiz ad/soyad', 'results': []})
        ad = sanitize_input(ad)
        soyad = sanitize_input(soyad)
        data = safe_request(f"{API_BASE}/ailebirey", {'name': ad, 'surname': soyad})
    
    return jsonify(format_response(data))

@app.route('/api/medenicinsiyet')
@rate_limit
def api_medenicinsiyet():
    ad = request.args.get('ad', '').strip().upper()
    soyad = request.args.get('soyad', '').strip().upper()
    tc = request.args.get('tc', '').strip()
    
    if tc:
        if not validate_tc(tc):
            return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
        data = safe_request(f"{API_BASE}/tc-medenicinsiyet", {'tc': tc})
    else:
        if not ad or not soyad:
            return jsonify({'success': False, 'message': 'Ad ve soyad veya TC zorunludur', 'results': []})
        if not validate_ad_soyad(ad) or not validate_ad_soyad(soyad):
            return jsonify({'success': False, 'message': 'Geçersiz ad/soyad', 'results': []})
        ad = sanitize_input(ad)
        soyad = sanitize_input(soyad)
        data = safe_request(f"{API_BASE}/medenicinsiyet", {'name': ad, 'surname': soyad})
    
    return jsonify(format_response(data))

@app.route('/api/gsm')
@rate_limit
def api_gsm():
    gsm = request.args.get('gsm', '').strip()
    
    if not gsm:
        return jsonify({'success': False, 'message': 'GSM zorunludur', 'results': []})
    
    gsm_valid = validate_gsm(gsm)
    if not gsm_valid:
        return jsonify({'success': False, 'message': 'Geçersiz GSM', 'results': []})
    
    data = safe_request(f"{API_BASE}/gsm", {'gsm': gsm_valid})
    return jsonify(format_response(data))

@app.route('/api/gsm2')
@rate_limit
def api_gsm2():
    gsm = request.args.get('gsm', '').strip()
    
    if not gsm:
        return jsonify({'success': False, 'message': 'GSM zorunludur', 'results': []})
    
    gsm_valid = validate_gsm(gsm)
    if not gsm_valid:
        return jsonify({'success': False, 'message': 'Geçersiz GSM', 'results': []})
    
    data = safe_request(f"{API_BASE}/gsm2", {'gsm': gsm_valid})
    return jsonify(format_response(data))

@app.route('/api/aile')
@rate_limit
def api_aile():
    tc = request.args.get('tc', '').strip()
    
    if not tc:
        return jsonify({'success': False, 'message': 'TC zorunludur', 'results': []})
    if not validate_tc(tc):
        return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
    
    data = safe_request(f"{API_BASE}/aile", {'tc': tc})
    return jsonify(format_response(data))

@app.route('/api/sulale')
@rate_limit
def api_sulale():
    tc = request.args.get('tc', '').strip()
    
    if not tc:
        return jsonify({'success': False, 'message': 'TC zorunludur', 'results': []})
    if not validate_tc(tc):
        return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
    
    data = safe_request(f"{API_BASE}/sulale", {'tc': tc})
    return jsonify(format_response(data))

@app.route('/api/hane')
@rate_limit
def api_hane():
    tc = request.args.get('tc', '').strip()
    
    if not tc:
        return jsonify({'success': False, 'message': 'TC zorunludur', 'results': []})
    if not validate_tc(tc):
        return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
    
    data = safe_request(f"{API_BASE}/hane", {'tc': tc})
    return jsonify(format_response(data))

@app.route('/api/isyeri')
@rate_limit
def api_isyeri():
    tc = request.args.get('tc', '').strip()
    
    if not tc:
        return jsonify({'success': False, 'message': 'TC zorunludur', 'results': []})
    if not validate_tc(tc):
        return jsonify({'success': False, 'message': 'Geçersiz TC', 'results': []})
    
    data = safe_request(f"{API_BASE}/isyeri", {'tc': tc})
    return jsonify(format_response(data))

# ==================== SEO DOSYALARI ====================
@app.route('/sitemap.xml')
def sitemap():
    site_url = "https://kahinfreepanel.2026tr.xyz"
    return app.response_class(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
    <url><loc>{site_url}/</loc><priority>1.0</priority><changefreq>daily</changefreq></url>
    <url><loc>{site_url}/ad-soyad-sorgu</loc><priority>0.9</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/tc-sorgu</loc><priority>0.9</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/ise-giris-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/ikametgah-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/aile-birey-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/medeni-durum-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/gsm-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/aile-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/sulale-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/hane-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
    <url><loc>{site_url}/isyeri-sorgu</loc><priority>0.8</priority><changefreq>weekly</changefreq></url>
</urlset>""",
        mimetype='application/xml'
    )

@app.route('/robots.txt')
def robots():
    return """User-agent: *
Allow: /
Sitemap: https://kahinfreepanel.2026tr.xyz/sitemap.xml
"""

# ==================== STATİK DOSYALAR ====================
@app.route('/static/<path:path>')
def serve_static(path):
    return send_from_directory('static', path)

# ==================== HATA SAYFALARI ====================
@app.errorhandler(404)
def not_found(error):
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'success': False, 'message': 'Sunucu hatası'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
