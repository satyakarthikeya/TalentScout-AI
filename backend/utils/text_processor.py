"""Text processing utilities for extracting candidate information."""
import re
from typing import Optional, List


def extract_email(text: str) -> Optional[str]:
    """
    Extract email address from text using regex.
    
    Args:
        text: Input text to search for email
        
    Returns:
        Email address if found, None otherwise
    """
    pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    match = re.search(pattern, text)
    return match.group(0) if match else None


def extract_phone(text: str) -> Optional[str]:
    """
    Extract Indian phone number from text (with or without +91).
    
    Args:
        text: Input text to search for phone number
        
    Returns:
        Phone number in format +91-XXXXX-XXXXX if found, None otherwise
    """
    # Remove common phone number separators first
    cleaned = re.sub(r'[\s\-\(\)\.]+', '', text)
    
    # Try to match +91 followed by 10 digits
    pattern_with_code = r'\+?91(\d{10})'
    match = re.search(pattern_with_code, cleaned)
    if match:
        digits = match.group(1)
        # Format as +91-XXXXX-XXXXX
        return f"+91-{digits[:5]}-{digits[5:]}"
    
    # Fallback: Match 10-digit number and add +91
    pattern_no_code = r'\b(\d{10})\b'
    match = re.search(pattern_no_code, cleaned)
    if match:
        digits = match.group(1)
        return f"+91-{digits[:5]}-{digits[5:]}"
    
    return None


def extract_experience(text: str) -> Optional[int]:
    """
    Extract years of experience from text.
    
    Args:
        text: Input text to search for experience
        
    Returns:
        Years of experience as integer if found, None otherwise
    """
    text_lower = text.lower()
    
    # Check for fresher keywords
    fresher_keywords = [
        "fresher", "fresh graduate", "fresh grad", 
        "student", "no experience", "just graduated"
    ]
    
    for keyword in fresher_keywords:
        if keyword in text_lower:
            return 0

    patterns = [
        r'(\d+)\s*years?\s*of\s*experience',
        r'(\d+)\s*years?',
        r'(\d+)\s*yrs?'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text_lower)
        if match:
            return int(match.group(1))
    return None


def extract_tech_stack(text: str) -> List[str]:
    """
    Extract technology keywords from text.
    
    Args:
        text: Input text to search for technologies
        
    Returns:
        List of technology names found
    """
    techs = [
        'python', 'javascript', 'java', 'c++', 'c#', 'rust', 'go', 'golang',
        'typescript', 'ruby', 'php', 'swift', 'kotlin', 'scala',
        'react', 'vue', 'angular', 'svelte', 'nextjs', 'next.js',
        'django', 'flask', 'fastapi', 'express', 'node', 'nodejs', 'node.js',
        'spring', 'laravel', 'rails',
        'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'cassandra',
        'elasticsearch', 'sqlite', 'oracle', 'dynamodb',
        'aws', 'azure', 'gcp', 'google cloud', 'heroku', 'digitalocean',
        'docker', 'kubernetes', 'k8s', 'jenkins', 'gitlab', 'github actions',
        'terraform', 'ansible', 'nginx', 'apache',
        'html', 'css', 'sass', 'tailwind', 'bootstrap',
        'graphql', 'rest', 'api', 'microservices',
        'git', 'linux', 'bash', 'shell'
    ]
    
    text_lower = text.lower()
    found = []
    
    for tech in techs:
        if tech in text_lower:
            # Capitalize properly
            if tech in ['nodejs', 'node.js']:
                formatted = 'Node.js'
            elif tech in ['nextjs', 'next.js']:
                formatted = 'Next.js'
            elif tech == 'c++':
                formatted = 'C++'
            elif tech == 'c#':
                formatted = 'C#'
            elif tech == 'golang':
                formatted = 'Go'
            elif tech == 'k8s':
                formatted = 'Kubernetes'
            else:
                formatted = tech.capitalize()
            
            if formatted not in found:
                found.append(formatted)
    
    return found


def extract_position(text: str) -> Optional[str]:
    """
    Extract job position/role from text.
    
    Args:
        text: Input text
        
    Returns:
        Position name if found, None otherwise
    """
    # Specific role keywords to look for
    role_keywords = [
        "developer", "engineer", "designer", "manager", "architect", 
        "scientist", "consultant", "analyst", "administrator",
        "lead", "head", "director", "vp", "chief", "cto", "ceo", "cpo",
        "intern", "trainee", "student", "graduate",
        "frontend", "backend", "full stack", "full-stack", "devops", "sre", "qa"
    ]
    
    # 1. Look for explicit patterns first "I am a X", "Working as X"
    explicit_patterns = [
        r"(?:i'm|i am|working as|role is|position is)\s+(?:a|an)\s+([a-zA-Z\s\-]+?)(?:\s+at|\s+for|\.|,|$)",
        r"(?:looking for|applying for)\s+(?:a|an)\s+([a-zA-Z\s\-]+?)(?:\s+role|\s+position|\.|,|$)"
    ]
    
    for pattern in explicit_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip()
            # Verify the candidate string contains at least one role keyword to be safe
            # or is a reasonable length and structure (e.g. "Software Engineer")
            if any(kw in candidate.lower() for kw in role_keywords) or len(candidate.split()) <= 4:
                return candidate.title()

    # 2. Keyword scanning with context
    text_lower = text.lower()
    words = text.split()
    
    for keyword in role_keywords:
        if keyword in text_lower:
            # Find the keyword in the word list
            for i, word in enumerate(words):
                if keyword in word.lower():
                    # Capture surrounding words that might be part of the title
                    # e.g., "Senior Software Engineer" -> capture "Senior Software" before "Engineer"
                    
                    # Look back 2 words
                    start = max(0, i-2)
                    # Look forward 1 word (e.g. "Engineer II")
                    end = min(len(words), i+2)
                    
                    # Heuristic: extend left if words are capitalized or standard prefixes
                    chunk = words[start:end]
                    
                    # Clean up punctuation
                    cleaned_chunk = [re.sub(r'[^\w\-]', '', w) for w in chunk]
                    return " ".join(cleaned_chunk).title()
            
    return None


def extract_location(text: str) -> Optional[str]:
    """
    Extract location (City/State) from text.
    
    Args:
        text: Input text
        
    Returns:
        Location string if found, None otherwise
    """
    # Patterns for location context
    patterns = [
        r'\b(?:live in|living in|based in|from|located in|at)\s+([A-Z][a-z]+(?:[\s,]+[A-Z][a-z]+)*)',
        r'\b([A-Z][a-z]+(?:[\s,]+[A-Z][a-z]+)*)\s+(?:area|city|region)',
        r'(?:currently in)\s+([A-Z][a-z]+(?:[\s,]+[A-Z][a-z]+)*)'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            loc = match.group(1).strip()
            # Filter out common false positives
            if loc.lower() not in ["company", "university", "school", "home", "office"]:
                return loc
    
    return None


def extract_name(text: str) -> Optional[str]:
    """
    Extract name from text with case-insensitive matching.
    
    Args:
        text: Input text to search for name
        
    Returns:
        Name if found (title-cased), None otherwise
    """
    # Look for patterns like "I'm john doe" or "my name is jane smith" (case-insensitive)
    name_patterns = [
        r"(?:i'm|i am|my name is|call me)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)",
        r"^([a-zA-Z]+(?:\s+[a-zA-Z]+)?)(?:\s|,|\.)",
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            name = match.group(1).strip()
            # Title-case the result (e.g., "john" -> "John", "john doe" -> "John Doe")
            return name.title()
    
    # Fallback: If input is short (1-3 words) and looks like a name, accept it
    text_stripped = text.strip()
    words = text_stripped.split()
    
    if 1 <= len(words) <= 3:
        # Check if all words are alphabetic (no numbers or special chars)
        if all(word.isalpha() for word in words):
            # Return title-cased name
            return text_stripped.title()
    
    return None

