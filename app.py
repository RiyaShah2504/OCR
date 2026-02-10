from flask import Flask, request, jsonify
from flask_cors import CORS
import redis
import json
import os
from datetime import datetime
import uuid
import base64
from werkzeug.utils import secure_filename
import ssl

app = Flask(__name__)
CORS(app, origins=["https://tax-companion-app.lovable.app", "http://localhost:*"])

# Load environment variables
from dotenv import load_dotenv

load_dotenv()

# Redis Cloud Configuration - Direct values (no placeholder needed!)
REDIS_HOST = 'redis-17490.c330.asia-south1-1.gce.cloud.redislabs.com'
REDIS_PORT = 17490
REDIS_PASSWORD = 'T3fhTPEx87yVRf1P60rTkBnSOXgagfc9'

# Initialize Redis connection with proper SSL settings
try:
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        password=REDIS_PASSWORD,
        decode_responses=True
    )
    # Test connection
    redis_client.ping()
    print("✅ Connected to Redis Cloud successfully!")
except Exception as e:
    print(f"❌ Redis connection failed: {e}")
    redis_client = None

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'pdf', 'tiff'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# ==================== HEALTH CHECK ====================
@app.route('/health', methods=['GET'])
def health_check():
    redis_status = "connected" if redis_client and redis_client.ping() else "disconnected"
    return jsonify({
        "status": "healthy",
        "redis": redis_status,
        "timestamp": datetime.utcnow().isoformat()
    })


# ==================== OCR ENDPOINTS ====================

@app.route('/api/ocr/upload', methods=['POST'])
def upload_document():
    """Upload document for OCR processing"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "Invalid file type"}), 400

        # Generate unique ID for this document
        doc_id = str(uuid.uuid4())
        filename = secure_filename(file.filename)
        file_path = os.path.join(UPLOAD_FOLDER, f"{doc_id}_{filename}")

        # Save file
        file.save(file_path)

        # Get file size
        file_size = os.path.getsize(file_path)

        # Store metadata in Redis
        metadata = {
            "doc_id": doc_id,
            "filename": filename,
            "file_path": file_path,
            "file_size": file_size,
            "upload_time": datetime.utcnow().isoformat(),
            "status": "uploaded",
            "n8n_processed": False
        }

        if redis_client:
            redis_client.setex(
                f"document:{doc_id}",
                86400,  # 24 hours expiry
                json.dumps(metadata)
            )
            # Add to processing queue
            redis_client.lpush("ocr:queue", doc_id)

        return jsonify({
            "success": True,
            "doc_id": doc_id,
            "filename": filename,
            "message": "Document uploaded successfully"
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ocr/status/<doc_id>', methods=['GET'])
def get_ocr_status(doc_id):
    """Get OCR processing status"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        doc_data = redis_client.get(f"document:{doc_id}")
        if not doc_data:
            return jsonify({"error": "Document not found"}), 404

        metadata = json.loads(doc_data)

        # Check for OCR results
        ocr_result = redis_client.get(f"ocr:result:{doc_id}")
        if ocr_result:
            metadata['ocr_result'] = json.loads(ocr_result)

        return jsonify(metadata), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ocr/result/<doc_id>', methods=['GET'])
def get_ocr_result(doc_id):
    """Get OCR extraction result"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        ocr_result = redis_client.get(f"ocr:result:{doc_id}")
        if not ocr_result:
            return jsonify({"error": "OCR result not found"}), 404

        result_data = json.loads(ocr_result)
        return jsonify(result_data), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ocr/webhook', methods=['POST'])
def ocr_webhook():
    """Webhook endpoint for n8n to send OCR results"""
    try:
        data = request.get_json()

        if not data or 'doc_id' not in data:
            return jsonify({"error": "Invalid payload"}), 400

        doc_id = data['doc_id']

        # Update document metadata
        if redis_client:
            doc_data = redis_client.get(f"document:{doc_id}")
            if doc_data:
                metadata = json.loads(doc_data)
                metadata['status'] = 'processed'
                metadata['n8n_processed'] = True
                metadata['processed_time'] = datetime.utcnow().isoformat()
                redis_client.setex(
                    f"document:{doc_id}",
                    86400,
                    json.dumps(metadata)
                )

            # Store OCR result
            ocr_result = {
                "doc_id": doc_id,
                "extracted_text": data.get('extracted_text', ''),
                "confidence": data.get('confidence', 0),
                "entities": data.get('entities', {}),
                "processed_at": datetime.utcnow().isoformat()
            }
            redis_client.setex(
                f"ocr:result:{doc_id}",
                86400,
                json.dumps(ocr_result)
            )

        return jsonify({
            "success": True,
            "message": "OCR result stored successfully"
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== TAX DOCUMENT ENDPOINTS ====================

@app.route('/api/tax/documents', methods=['GET'])
def list_tax_documents():
    """List all tax documents"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        # Get all document keys
        doc_keys = redis_client.keys("document:*")
        documents = []

        for key in doc_keys:
            doc_data = redis_client.get(key)
            if doc_data:
                doc = json.loads(doc_data)
                # Get OCR result if available
                doc_id = doc.get('doc_id')
                ocr_result = redis_client.get(f"ocr:result:{doc_id}")
                if ocr_result:
                    doc['has_ocr'] = True
                documents.append(doc)

        return jsonify({
            "success": True,
            "count": len(documents),
            "documents": documents
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/tax/extract/<doc_id>', methods=['POST'])
def extract_tax_data(doc_id):
    """Extract structured tax data from OCR result"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        ocr_result = redis_client.get(f"ocr:result:{doc_id}")
        if not ocr_result:
            return jsonify({"error": "OCR result not found"}), 404

        result_data = json.loads(ocr_result)
        extracted_text = result_data.get('extracted_text', '')

        # Basic tax data extraction (you can enhance this with NLP)
        tax_data = {
            "doc_id": doc_id,
            "extracted_fields": {},
            "raw_text": extracted_text
        }

        # Store structured tax data
        redis_client.setex(
            f"tax:data:{doc_id}",
            86400,
            json.dumps(tax_data)
        )

        return jsonify({
            "success": True,
            "tax_data": tax_data
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== QUEUE MANAGEMENT ====================

@app.route('/api/queue/next', methods=['GET'])
def get_next_document():
    """Get next document from processing queue (for n8n polling)"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        doc_id = redis_client.rpop("ocr:queue")
        if not doc_id:
            return jsonify({"message": "Queue is empty"}), 200

        doc_data = redis_client.get(f"document:{doc_id}")
        if not doc_data:
            return jsonify({"error": "Document not found"}), 404

        metadata = json.loads(doc_data)

        # Read file and encode as base64
        try:
            with open(metadata['file_path'], 'rb') as f:
                file_content = base64.b64encode(f.read()).decode('utf-8')
            metadata['file_content'] = file_content
        except:
            pass

        return jsonify(metadata), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/queue/stats', methods=['GET'])
def get_queue_stats():
    """Get queue statistics"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis not available"}), 503

        queue_length = redis_client.llen("ocr:queue")
        total_docs = len(redis_client.keys("document:*"))
        processed_docs = len(redis_client.keys("ocr:result:*"))

        return jsonify({
            "queue_length": queue_length,
            "total_documents": total_docs,
            "processed_documents": processed_docs,
            "pending_documents": total_docs - processed_docs
        }), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ==================== UTILITY ENDPOINTS ====================

@app.route('/api/redis/test', methods=['GET'])
def test_redis():
    """Test Redis connection"""
    try:
        if not redis_client:
            return jsonify({"error": "Redis client not initialized"}), 503

        redis_client.ping()
        return jsonify({
            "success": True,
            "message": "Redis connection successful",
            "host": REDIS_HOST,
            "port": REDIS_PORT
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)