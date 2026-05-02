"""Web application module for scanned file organizer."""

from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session, jsonify
import os
import tempfile
import json
from pathlib import Path
import shutil
from werkzeug.utils import secure_filename

# Add parent directory to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from ingest.scanner import FileScanner
from ocr.extractor import OCRExtractor
from extract.metadata import MetadataExtractor
from group.clustering import ClusterGenerator, SimilarityScorer
from output.exporter import Exporter

# Import database models
from .models import db, ProcessingSession, Cluster, File, ClusterRelationship

app = Flask(__name__)
app.config['SECRET_KEY'] = 'scanned-file-organizer-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///clusters.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize database
db.init_app(app)

# Create database tables
with app.app_context():
    db.create_all()

# Ensure upload and results directories exist
upload_base = Path(__file__).parent.parent / app.config['UPLOAD_FOLDER']
results_base = Path(__file__).parent.parent / app.config['RESULTS_FOLDER']
upload_base.mkdir(exist_ok=True)
results_base.mkdir(exist_ok=True)

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg', 'tiff', 'tif'}

def store_processing_results(session_id, uploaded_files, results, threshold):
    """Store processing results in the database."""
    try:
        # Create processing session
        proc_session = ProcessingSession(
            session_id=session_id,
            threshold=threshold,
            total_files=len(uploaded_files),
            total_clusters=results.get('clusters_created', 0)
        )
        db.session.add(proc_session)
        db.session.flush()  # Get the session ID

        # Store files
        file_objects = []
        for file_path in uploaded_files:
            path_obj = Path(file_path)
            file_obj = File(
                session_id=proc_session.id,
                file_path=file_path,
                file_name=path_obj.name,
                file_size=path_obj.stat().st_size,
                extension=path_obj.suffix.lower().lstrip('.')
            )
            file_objects.append(file_obj)
            db.session.add(file_obj)

        # Read cluster data from CSV
        csv_path = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id / 'clusters.csv'
        cluster_data = {}
        if csv_path.exists():
            import csv
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cluster_id = int(row['cluster_id'])
                    if cluster_id not in cluster_data:
                        cluster_data[cluster_id] = []
                    cluster_data[cluster_id].append(row)

        # Store clusters
        for cluster_id, files in cluster_data.items():
            if files:
                # Generate cluster name from first file's data
                first_file = files[0]
                cluster_name = f"Cluster {cluster_id}"

                # Try to get better cluster name from metadata
                if 'label' in first_file and first_file['label'] != f"Cluster ({len(files)} files)":
                    cluster_name = first_file['label']
                elif 'common_keywords' in first_file and first_file['common_keywords']:
                    # Use top common keywords as cluster name
                    top_keywords = first_file['common_keywords'][:3]  # Top 3 keywords
                    cluster_name = " ".join(top_keywords)

                cluster = Cluster(
                    cluster_id=cluster_id,
                    session_id=proc_session.id,
                    name=cluster_name,
                    file_count=len(files),
                    common_fields=first_file.get('common_values', {})  # Store common fields
                )
                db.session.add(cluster)
                db.session.flush()

                # Associate files with cluster
                for file_data in files:
                    file_name = file_data['file_name']
                    # Find the corresponding file object
                    for file_obj in file_objects:
                        if file_obj.file_name == file_name:
                            file_obj.cluster_id = cluster.id
                            break

        db.session.commit()

    except Exception as e:
        db.session.rollback()
        print(f"Error storing results in database: {e}")
        # Don't fail the whole process if database storage fails

def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Home page with file upload form."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_files():
    """Handle file upload and processing."""
    if 'files' not in request.files:
        flash('No files selected')
        return redirect(request.url)

    files = request.files.getlist('files')
    if not files or files[0].filename == '':
        flash('No files selected')
        return redirect(request.url)

    # Get processing options
    threshold = float(request.form.get('threshold', 0.5))
    organize_files = 'organize' in request.form

    # Create temporary directory for this session
    session_id = str(hash(str(files)))  # Simple session ID
    upload_dir = Path(__file__).parent.parent / app.config['UPLOAD_FOLDER'] / session_id
    results_dir = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id

    upload_dir.mkdir(exist_ok=True)
    results_dir.mkdir(exist_ok=True)

    # Save uploaded files
    uploaded_files = []
    for file in files:
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file_path = upload_dir / filename
            file.save(file_path)
            uploaded_files.append(str(file_path))

    if not uploaded_files:
        flash('No valid files uploaded')
        return redirect(url_for('index'))

    try:
        # Process files
        results, storage = process_files(uploaded_files, str(results_dir), threshold, organize_files)

        # Store results in database
        store_processing_results(session_id, uploaded_files, storage, threshold)

        # Store results in session for display
        session['results'] = results
        session['session_id'] = session_id

        return redirect(url_for('results'))

    except Exception as e:
        flash(f'Error processing files: {str(e)}')
        return redirect(url_for('index'))

@app.route('/results')
def results():
    """Display processing results."""
    if 'results' not in session:
        return redirect(url_for('index'))

    results = session['results']
    session_id = session.get('session_id', '')

    # Read the report file
    report_path = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id / 'report.txt'
    report_content = ""
    if report_path.exists():
        with open(report_path, 'r') as f:
            report_content = f.read()

    # Read the CSV data
    csv_path = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id / 'clusters.csv'
    csv_data = []
    if csv_path.exists():
        import csv
        with open(csv_path, 'r') as f:
            reader = csv.DictReader(f)
            csv_data = list(reader)

    return render_template('results.html',
                         results=results,
                         report=report_content,
                         csv_data=csv_data,
                         session_id=session_id)

@app.route('/download/<session_id>/<filename>')
def download_file(session_id, filename):
    """Download result files."""
    file_path = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id / filename
    if file_path.exists():
        return send_file(file_path, as_attachment=True)
    flash('File not found')
    return redirect(url_for('results'))

@app.route('/organized/<session_id>')
def view_organized(session_id):
    """View organized files structure."""
    organized_dir = Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id / 'organized_files'

    if not organized_dir.exists():
        flash('Organized files not found')
        return redirect(url_for('results'))

    # Get directory structure
    structure = {}
    for root, dirs, files in os.walk(organized_dir):
        rel_root = os.path.relpath(root, organized_dir)
        if rel_root == '.':
            rel_root = ''
        structure[rel_root] = files

    return render_template('organized.html',
                         structure=structure,
                         session_id=session_id)

def process_files(file_paths, output_dir, threshold=0.5, organize_files=False):
    """Process uploaded files using the core application logic."""
    # Initialize components
    scanner = FileScanner()
    metadata_extractor = MetadataExtractor()
    exporter = Exporter(output_dir)

    # Validate files
    file_infos = []
    for path in file_paths:
        file_info = {
            'path': path,
            'name': Path(path).name,
            'extension': Path(path).suffix.lower().lstrip('.'),
            'size_bytes': os.path.getsize(path),
            'is_readable': os.access(path, os.R_OK)
        }
        file_infos.append(file_info)

    validated = scanner.validate_files(file_infos)
    valid_files = validated['valid']

    if not valid_files:
        raise ValueError('No valid files to process')

    # Extract text and metadata
    enriched_files = []
    ocr_extractor = OCRExtractor()

    for file in valid_files:
        try:
            # Extract text via OCR
            ocr_result = ocr_extractor.extract_text(file['path'])
            text = ocr_result.get('text', '')

            # Extract metadata
            fields = metadata_extractor.extract_fields(text)
            keywords = metadata_extractor.extract_keywords(text)
            summary = metadata_extractor.get_text_summary(text)

            # Build enriched record
            enriched_file = {
                **file,
                'text': text,
                'text_length': len(text),
                'fields': fields,
                'keywords': keywords,
                'summary': summary,
                'ocr_success': ocr_result.get('success', False)
            }

            enriched_files.append(enriched_file)

        except Exception as e:
            print(f"Warning: Error processing {file['name']}: {e}")
            continue

    # Generate clusters
    cluster_generator = ClusterGenerator(threshold=threshold)
    clusters = cluster_generator.generate_clusters(enriched_files)

    # Build file metadata and cluster summaries for storage
    file_data = []
    cluster_data = []
    file_data_map = {}

    # Build a base file lookup with metadata
    for file in valid_files:
        file_data_map[file['path']] = {
            'path': file['path'],
            'name': file['name'],
            'file_size': file['size_bytes'],
            'extension': file['extension'],
            'ocr_text': None,
            'extracted_metadata': {}
        }

    for cluster_id, cluster in enumerate(clusters):
        metadata = cluster_generator.generate_cluster_labels(cluster)
        cluster_files = []
        for file in cluster:
            file['_cluster_metadata'] = metadata
            file_data_map[file['path']]['ocr_text'] = file.get('text', '')
            file_data_map[file['path']]['extracted_metadata'] = file.get('fields', {})
            file_data_map[file['path']]['cluster_id'] = cluster_id
            cluster_files.append({'path': file['path'], 'name': file['name']})

        cluster_data.append({
            'cluster_id': cluster_id,
            'label': metadata.get('label', f'Cluster {cluster_id}'),
            'size': len(cluster),
            'common_fields': metadata.get('common_values', {}),
            'files': cluster_files
        })

    file_data = list(file_data_map.values())

    # Export results
    results = {
        'success': True,
        'files_processed': len(enriched_files),
        'clusters_created': len(clusters),
        'exports': {}
    }

    # Export to JSON
    json_file = exporter.export_clusters_to_json(clusters)
    results['exports']['json'] = Path(json_file).name

    # Export to CSV
    csv_file = exporter.export_clusters_to_csv(clusters)
    results['exports']['csv'] = Path(csv_file).name

    # Generate report
    report_file = exporter.generate_report(clusters)
    results['exports']['report'] = Path(report_file).name

    # Organize files if requested
    if organize_files:
        organize_dir = Path(output_dir) / 'organized_files'
        org_results = exporter.organize_files_by_cluster(clusters, str(organize_dir))
        results['exports']['organized'] = 'organized_files'
        results['organized_stats'] = org_results

    # Return both summary results and full data for storage
    storage = {
        'clusters_data': cluster_data,
        'file_data': file_data
    }

    return results, storage


def get_processing_session(session_id):
    """Retrieve a processing session by session_id."""
    return ProcessingSession.query.filter_by(session_id=session_id).first()


def normalize_session_clusters(proc_session):
    """Update cluster counts and totals after manual review."""
    total_files = 0
    for cluster in proc_session.clusters:
        cluster.file_count = len(cluster.files)
        total_files += len(cluster.files)

    proc_session.total_files = total_files
    proc_session.total_clusters = len([c for c in proc_session.clusters if c.file_count > 0])
    db.session.commit()


def export_session_outputs(proc_session, output_dir, organize=False):
    """Regenerate export assets from the stored session data."""
    normalize_session_clusters(proc_session)

    clusters = []
    for cluster in sorted(proc_session.clusters, key=lambda c: c.cluster_id):
        file_list = []
        for file_obj in cluster.files:
            file_entry = {
                'path': file_obj.file_path,
                'name': file_obj.file_name,
                'extension': file_obj.extension,
                'size_bytes': file_obj.file_size,
                'ocr_text': file_obj.ocr_text,
                'fields': file_obj.extracted_metadata or {},
                '_cluster_metadata': {
                    'label': cluster.name,
                    'common_values': cluster.common_fields or {}
                }
            }
            file_list.append(file_entry)

        if not file_list:
            continue

        clusters.append(file_list)

    exporter = Exporter(output_dir)
    json_file = exporter.export_clusters_to_json(clusters)
    csv_file = exporter.export_clusters_to_csv(clusters)
    report_file = exporter.generate_report(clusters)

    exports = {
        'json': Path(json_file).name,
        'csv': Path(csv_file).name,
        'report': Path(report_file).name
    }

    org_results = None
    if organize:
        organize_dir = Path(output_dir) / 'organized_files'
        org_results = exporter.organize_files_by_cluster(clusters, str(organize_dir))
        exports['organized'] = 'organized_files'

    return exports, org_results


def build_review_context(proc_session):
    """Build data for review templates."""
    cluster_choices = []
    for cluster in sorted(proc_session.clusters, key=lambda c: c.cluster_id):
        cluster_choices.append({
            'id': cluster.id,
            'label': cluster.name,
            'cluster_id': cluster.cluster_id,
            'file_count': cluster.file_count
        })

    review_files = []
    for file_obj in sorted(proc_session.files, key=lambda f: f.file_name):
        metadata_summary = []
        if file_obj.extracted_metadata:
            for key, value in (file_obj.extracted_metadata or {}).items():
                metadata_summary.append(f"{key}: {', '.join(value) if isinstance(value, list) else value}")
        review_files.append({
            'id': file_obj.id,
            'name': file_obj.file_name,
            'path': file_obj.file_path,
            'size': file_obj.file_size,
            'extension': file_obj.extension,
            'cluster_id': file_obj.cluster_id,
            'cluster_name': file_obj.cluster.name if file_obj.cluster else 'Unassigned',
            'metadata_summary': '; '.join(metadata_summary)[:200]
        })

    return cluster_choices, review_files

@app.route('/review/<session_id>', methods=['GET', 'POST'])
def review_clusters(session_id):
    """Display and update manual cluster review assignments."""
    proc_session = get_processing_session(session_id)
    if not proc_session:
        flash('Processing session not found')
        return redirect(url_for('index'))

    if request.method == 'POST':
        updated = False
        for key, value in request.form.items():
            if key.startswith('cluster_file_'):
                file_id = int(key.replace('cluster_file_', ''))
                new_cluster_id = int(value)
                file_obj = File.query.get(file_id)
                if file_obj and file_obj.session_id == proc_session.id and file_obj.cluster_id != new_cluster_id:
                    file_obj.cluster_id = new_cluster_id
                    updated = True

        if updated:
            db.session.commit()

        reorganize = 'reorganize' in request.form
        exports, org_results = export_session_outputs(
            proc_session,
            Path(__file__).parent.parent / app.config['RESULTS_FOLDER'] / session_id,
            organize=reorganize
        )

        if 'results' in session:
            session_results = session['results']
            session_results['exports'].update(exports)
            if org_results is not None:
                session_results['exports']['organized'] = 'organized_files'
            session['results'] = session_results

        flash('Review changes saved and export assets were updated.')
        return redirect(url_for('review_clusters', session_id=session_id))

    cluster_choices, review_files = build_review_context(proc_session)
    return render_template('review.html', clusters=cluster_choices, files=review_files, session=proc_session, session_id=session_id)

@app.route('/graph')
def graph():
    """Display cluster graph visualization."""
    return render_template('graph.html')

@app.route('/api/clusters')
def get_clusters():
    """API endpoint to get all clusters for graph visualization."""
    try:
        # Get all processing sessions
        sessions = ProcessingSession.query.all()

        # Get all clusters with their files
        clusters_data = []
        for session in sessions:
            for cluster in session.clusters:
                cluster_info = {
                    'id': f"{session.session_id}_{cluster.cluster_id}",
                    'session_id': session.session_id,
                    'cluster_id': cluster.cluster_id,
                    'name': cluster.name,
                    'file_count': cluster.file_count,
                    'threshold': session.threshold,
                    'files': [{
                        'name': file.file_name,
                        'size': file.file_size,
                        'extension': file.extension
                    } for file in cluster.files]
                }
                clusters_data.append(cluster_info)

        return jsonify({
            'clusters': clusters_data,
            'sessions': [{
                'session_id': s.session_id,
                'threshold': s.threshold,
                'total_files': s.total_files,
                'total_clusters': s.total_clusters,
                'created_at': s.created_at.isoformat()
            } for s in sessions]
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/cluster-relationships/<session_id>')
def get_cluster_relationships(session_id):
    """API endpoint to get relationships between clusters at different thresholds."""
    try:
        # For now, return empty relationships - this would be populated
        # when we implement multi-threshold analysis
        return jsonify({'relationships': []})

    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)