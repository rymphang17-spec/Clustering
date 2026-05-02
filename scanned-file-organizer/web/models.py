"""Database models for cluster storage and indexing."""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class ProcessingSession(db.Model):
    """Represents a file processing session."""
    __tablename__ = 'processing_sessions'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(64), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    threshold = db.Column(db.Float, nullable=False)
    total_files = db.Column(db.Integer, nullable=False)
    total_clusters = db.Column(db.Integer, nullable=False)

    # Relationships
    clusters = db.relationship('Cluster', backref='session', lazy=True, cascade='all, delete-orphan')
    files = db.relationship('File', backref='session', lazy=True, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<ProcessingSession {self.session_id}>'

class Cluster(db.Model):
    """Represents a cluster of similar files."""
    __tablename__ = 'clusters'

    id = db.Column(db.Integer, primary_key=True)
    cluster_id = db.Column(db.Integer, nullable=False)
    session_id = db.Column(db.Integer, db.ForeignKey('processing_sessions.id'), nullable=False)
    name = db.Column(db.String(500), nullable=False)
    file_count = db.Column(db.Integer, nullable=False)
    common_fields = db.Column(db.JSON, nullable=True)  # Store as JSON

    # Relationships
    files = db.relationship('File', backref='cluster', lazy=True)
    relationships = db.relationship('ClusterRelationship',
                                   foreign_keys='ClusterRelationship.cluster_a_id',
                                   backref='cluster_a', lazy=True)
    related_to = db.relationship('ClusterRelationship',
                                foreign_keys='ClusterRelationship.cluster_b_id',
                                backref='cluster_b', lazy=True)

    def __repr__(self):
        return f'<Cluster {self.cluster_id}: {self.name}>'

class File(db.Model):
    """Represents a file in the system."""
    __tablename__ = 'files'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('processing_sessions.id'), nullable=False)
    cluster_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=True)
    file_path = db.Column(db.String(1000), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    extension = db.Column(db.String(10), nullable=False)
    ocr_text = db.Column(db.Text, nullable=True)
    extracted_metadata = db.Column(db.JSON, nullable=True)  # Store as JSON

    def __repr__(self):
        return f'<File {self.file_name}>'

class ClusterRelationship(db.Model):
    """Represents relationships between clusters at different thresholds."""
    __tablename__ = 'cluster_relationships'

    id = db.Column(db.Integer, primary_key=True)
    cluster_a_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    cluster_b_id = db.Column(db.Integer, db.ForeignKey('clusters.id'), nullable=False)
    threshold = db.Column(db.Float, nullable=False)
    similarity_score = db.Column(db.Float, nullable=False)
    relationship_type = db.Column(db.String(50), nullable=False)  # 'merge', 'split', 'related'

    __table_args__ = (
        db.UniqueConstraint('cluster_a_id', 'cluster_b_id', 'threshold', name='unique_relationship'),
    )

    def __repr__(self):
        return f'<ClusterRelationship {self.cluster_a_id} -> {self.cluster_b_id} at {self.threshold}>'