"""File grouping and similarity scoring."""

import math
from typing import Dict, List, Set, Tuple, Optional
from collections import defaultdict


class SimilarityScorer:
    """Computes similarity scores between files."""
    
    def __init__(self, text_weight: float = 0.5, metadata_weight: float = 0.3, 
                 filename_weight: float = 0.2):
        """Initialize scorer with component weights.
        
        Args:
            text_weight: Weight for text similarity
            metadata_weight: Weight for metadata similarity
            filename_weight: Weight for filename similarity
        """
        self.text_weight = text_weight
        self.metadata_weight = metadata_weight
        self.filename_weight = filename_weight
        
        # Normalize weights
        total = text_weight + metadata_weight + filename_weight
        self.text_weight /= total
        self.metadata_weight /= total
        self.filename_weight /= total
    
    def jaccard_similarity(self, set1: Set[str], set2: Set[str]) -> float:
        """Compute Jaccard similarity between two sets.
        
        Args:
            set1: First set
            set2: Second set
            
        Returns:
            Similarity score 0-1
        """
        if not set1 and not set2:
            return 1.0
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def string_similarity(self, str1: str, str2: str) -> float:
        """Compute string similarity using longest common subsequence.
        
        Args:
            str1: First string
            str2: Second string
            
        Returns:
            Similarity score 0-1
        """
        if not str1 or not str2:
            return 0.0
        
        # Normalize strings
        str1 = str1.lower().strip()
        str2 = str2.lower().strip()
        
        if str1 == str2:
            return 1.0
        
        # Compute longest common subsequence length
        m, n = len(str1), len(str2)
        lcs = self._lcs_length(str1, str2)
        
        # Similarity as ratio of LCS to max length
        max_len = max(m, n)
        return lcs / max_len if max_len > 0 else 0.0
    
    def _lcs_length(self, str1: str, str2: str) -> int:
        """Compute length of longest common subsequence."""
        m, n = len(str1), len(str2)
        dp = [[0] * (n + 1) for _ in range(m + 1)]
        
        for i in range(1, m + 1):
            for j in range(1, n + 1):
                if str1[i - 1] == str2[j - 1]:
                    dp[i][j] = dp[i - 1][j - 1] + 1
                else:
                    dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])
        
        return dp[m][n]
    
    def score_file_pair(self, file1: Dict, file2: Dict) -> float:
        """Score similarity between two files.
        
        Args:
            file1: First file record with 'text', 'fields', 'keywords', 'filename'
            file2: Second file record with same structure
            
        Returns:
            Combined similarity score 0-1
        """
        # Extract components
        keywords1 = set(file1.get('keywords', []))
        keywords2 = set(file2.get('keywords', []))
        
        filename1 = file1.get('filename', file1.get('name', ''))
        filename2 = file2.get('filename', file2.get('name', ''))
        
        fields1 = file1.get('fields', {})
        fields2 = file2.get('fields', {})
        
        # Text similarity (based on keywords)
        text_sim = self.jaccard_similarity(keywords1, keywords2)
        
        # Metadata similarity (common field values)
        metadata_sim = self._score_metadata_similarity(fields1, fields2)
        
        # Filename similarity
        filename_sim = self.string_similarity(filename1, filename2)
        
        # Weighted combination
        score = (
            self.text_weight * text_sim +
            self.metadata_weight * metadata_sim +
            self.filename_weight * filename_sim
        )
        
        return score
    
    def _score_metadata_similarity(self, fields1: Dict, fields2: Dict) -> float:
        """Score similarity of metadata fields."""
        if not fields1 or not fields2:
            return 0.0
        
        common_fields = set(fields1.keys()) & set(fields2.keys())
        if not common_fields:
            return 0.0
        
        scores = []
        for field in common_fields:
            vals1 = set(str(v).lower() for v in fields1[field])
            vals2 = set(str(v).lower() for v in fields2[field])
            similarity = self.jaccard_similarity(vals1, vals2)
            scores.append(similarity)
        
        return sum(scores) / len(scores) if scores else 0.0


class ClusterGenerator:
    """Groups files into clusters based on similarity."""
    
    def __init__(self, threshold: float = 0.5):
        """Initialize cluster generator.
        
        Args:
            threshold: Minimum similarity score for grouping (0-1)
        """
        self.threshold = threshold
        self.scorer = SimilarityScorer()
    
    def generate_clusters(self, files: List[Dict]) -> List[List[Dict]]:
        """Generate clusters of similar files.
        
        Args:
            files: List of file records
            
        Returns:
            List of clusters, each containing similar files
        """
        if not files:
            return []
        
        if len(files) == 1:
            return [[files[0]]]
        
        # Build similarity graph based on pairwise thresholds
        adjacency = {i: set() for i in range(len(files))}
        for i in range(len(files)):
            for j in range(i + 1, len(files)):
                similarity = self.scorer.score_file_pair(files[i], files[j])
                if similarity >= self.threshold:
                    adjacency[i].add(j)
                    adjacency[j].add(i)
        
        # Find connected components in the similarity graph
        clusters = []
        visited = set()
        for i in range(len(files)):
            if i in visited:
                continue
            stack = [i]
            component = []
            while stack:
                node = stack.pop()
                if node in visited:
                    continue
                visited.add(node)
                component.append(files[node])
                for neighbor in adjacency[node]:
                    if neighbor not in visited:
                        stack.append(neighbor)
            clusters.append(component)
        
        return clusters
    
    def generate_cluster_labels(self, cluster: List[Dict]) -> Dict:
        """Generate descriptive label for a cluster.
        
        Args:
            cluster: List of files in cluster
            
        Returns:
            Dict with cluster metadata and suggested label
        """
        if not cluster:
            return {}
        
        # Collect common keywords and fields
        all_keywords = set()
        all_fields = defaultdict(list)
        
        for file in cluster:
            all_keywords.update(file.get('keywords', set()))
            for field, values in file.get('fields', {}).items():
                all_fields[field].extend(values)
        
        # Find most common field values
        common_values = {}
        for field, values in all_fields.items():
            if values:
                from collections import Counter
                most_common = Counter(values).most_common(1)[0][0]
                common_values[field] = most_common
        
        # Generate label from common fields
        label_parts = []
        if 'invoice_numbers' in common_values:
            label_parts.append(f"Invoice {common_values['invoice_numbers'][:10]}")
        if 'customer_id' in common_values:
            label_parts.append(f"Customer {common_values['customer_id']}")
        if 'dates' in common_values:
            label_parts.append(f"Date {common_values['dates'][:10]}")
        
        label = " - ".join(label_parts) or f"Cluster ({len(cluster)} files)"
        
        return {
            'label': label,
            'size': len(cluster),
            'common_keywords': list(all_keywords)[:10],
            'common_values': common_values
        }
