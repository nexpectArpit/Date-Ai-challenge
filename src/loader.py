"""
Loader module for streaming candidate JSONL data memory-efficiently.
"""

import json
import logging

logger = logging.getLogger(__name__)

def stream_candidates(filepath):
    """
    Generator yielding candidate dictionaries parsed from a JSONL file.
    Only keeps one candidate in memory at a time.
    """
    total_lines = 0
    corrupt_lines = 0
    
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            total_lines += 1
            line = line.strip()
            if not line:
                continue
            
            try:
                candidate = json.loads(line)
                # Verify minimum schema compliance before yielding
                if "candidate_id" in candidate and "profile" in candidate:
                    yield candidate
                else:
                    logger.warning(f"Line {total_lines}: Candidate record missing candidate_id or profile.")
                    corrupt_lines += 1
            except json.JSONDecodeError as e:
                logger.error(f"Line {total_lines}: Invalid JSON record. Error: {e}")
                corrupt_lines += 1
                
    if corrupt_lines > 0:
        logger.warning(f"Completed streaming. Total lines: {total_lines}, corrupt lines skipped: {corrupt_lines}")
