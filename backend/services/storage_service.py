"""Storage service for persisting candidate data."""
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional
from backend.config import settings


class StorageService:
    """Persist candidate data (JSON-based, no database)."""
    
    def __init__(self):
        """Initialize storage service."""
        self.data_dir = settings.data_dir
        os.makedirs(self.data_dir, exist_ok=True)
    
    def _extract_technical_qa(self, messages: List[Dict]) -> List[Dict]:
        """
        Extract technical questions and answers from conversation.
        
        Args:
            messages: List of conversation messages
            
        Returns:
            List of Q&A pairs with evaluation
        """
        qa_pairs = []
        
        # Find where technical assessment started (after info collection)
        tech_started = False
        current_question = None
        
        for i, msg in enumerate(messages):
            content = msg.get("content", "")
            role = msg.get("role", "")
            
            # Detect start of technical phase
            if role == "assistant" and any(phrase in content.lower() for phrase in [
                "technical question", "let's dive into", "phase 2", "technical assessment"
            ]):
                tech_started = True
            
            # During technical phase
            if tech_started:
                # Assistant asks a question
                if role == "assistant" and "?" in content:
                    # Extract just the question part (in case there's acknowledgment before it)
                    question_parts = content.split("?")
                    if question_parts:
                        # Find the last question in the message
                        for part in question_parts[:-1]:  # All parts except the last empty one
                            # Get the sentence containing the question
                            sentences = part.split(".")
                            question = sentences[-1].strip() + "?"
                            current_question = question
                
                # User answers
                elif role == "user" and current_question:
                    answer = content.strip()
                    
                    # Determine if answer seems correct (basic heuristic)
                    # A "good" answer is typically longer and contains technical terms
                    word_count = len(answer.split())
                    is_detailed = word_count >= 15
                    
                    # Check if next assistant message is positive
                    is_correct = None  # Unknown by default
                    if i + 1 < len(messages) and messages[i + 1]["role"] == "assistant":
                        next_response = messages[i + 1]["content"].lower()
                        positive_indicators = ["good", "great", "excellent", "correct", "right", "nice", "interesting"]
                        negative_indicators = ["not quite", "actually", "incorrect", "wrong", "let me clarify"]
                        
                        if any(ind in next_response for ind in positive_indicators):
                            is_correct = True
                        elif any(ind in next_response for ind in negative_indicators):
                            is_correct = False
                        else:
                            is_correct = "unknown"
                    
                    qa_pairs.append({
                        "question": current_question,
                        "answer": answer,
                        "is_correct": is_correct,
                        "answer_length_words": word_count,
                        "is_detailed_response": is_detailed
                    })
                    
                    current_question = None
        
        return qa_pairs
    
    async def save_session(self, session_id: str, candidate_info: Dict, messages: List[Dict]) -> str:
        """
        Save session with candidate info, email, and technical Q&A.
        
        Args:
            session_id: Unique session identifier
            candidate_info: Dictionary of candidate information
            messages: List of conversation messages
            
        Returns:
            session_id
        """
        # Extract technical Q&A pairs
        qa_data = self._extract_technical_qa(messages)
        
        # Calculate statistics
        total_questions = len(qa_data)
        correct_answers = sum(1 for qa in qa_data if qa["is_correct"] is True)
        incorrect_answers = sum(1 for qa in qa_data if qa["is_correct"] is False)
        unknown_answers = sum(1 for qa in qa_data if qa["is_correct"] == "unknown")
        
        # Save candidate data including email
        session_data = {
            "session_id": session_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            
            # Candidate Information
            "candidate": {
                "name": candidate_info.get("name"),
                "email": candidate_info.get("email"),  # NOW SAVED
                "phone": candidate_info.get("phone"),
                "position": candidate_info.get("position"),
                "experience_years": candidate_info.get("experience_years"),
                "location": candidate_info.get("location"),
                "tech_stack": candidate_info.get("tech_stack")
            },
            
            # Technical Assessment Results
            "technical_assessment": {
                "total_questions_asked": total_questions,
                "correct_answers": correct_answers,
                "incorrect_answers": incorrect_answers,
                "unknown_evaluation": unknown_answers,
                "questions_and_answers": qa_data
            },
            
            # Conversation Metrics
            "conversation_metrics": {
                "total_messages": len(messages),
                "bot_messages": len([m for m in messages if m["role"] == "assistant"]),
                "user_messages": len([m for m in messages if m["role"] == "user"])
            }
        }
        
        # Save to file
        filepath = os.path.join(self.data_dir, f"{session_id}.json")
        with open(filepath, "w") as f:
            json.dump(session_data, f, indent=2)
        
        return session_id
    
    async def load_session(self, session_id: str) -> Optional[Dict]:
        """
        Load session from file.
        
        Args:
            session_id: Unique session identifier
            
        Returns:
            Session data dictionary or None if not found
        """
        filepath = os.path.join(self.data_dir, f"{session_id}.json")
        if os.path.exists(filepath):
            with open(filepath, "r") as f:
                return json.load(f)
        return None
    
    async def list_sessions(self) -> List[Dict]:
        """
        List all saved sessions.
        
        Returns:
            List of session data dictionaries
        """
        sessions = []
        if os.path.exists(self.data_dir):
            for filename in os.listdir(self.data_dir):
                if filename.endswith(".json"):
                    filepath = os.path.join(self.data_dir, filename)
                    with open(filepath, "r") as f:
                        sessions.append(json.load(f))
        return sessions
