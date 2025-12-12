"""Candidate service with core screening logic."""
import json
from typing import Dict, List, Tuple
from backend.models import CandidateInfo, ConversationStage
from backend.services.llm_service import LLMService
from backend.prompts import get_system_prompt, EXTRACTION_PROMPT


class CandidateService:
    """Core screening logic."""
    
    def __init__(self):
        """Initialize candidate service."""
        self.llm = LLMService()
    
    async def _extract_with_llm(self, user_message: str, current_candidate_info: Dict) -> Dict:
        """
        Extract candidate information using LLM instead of regex.
        
        Args:
            user_message: User's input message
            current_candidate_info: Dictionary of currently collected candidate information
            
        Returns:
            Dictionary of extracted fields (only includes fields found in message)
        """
        # Format current info for context
        current_info_str = json.dumps(current_candidate_info, indent=2)
        
        # Build extraction prompt
        extraction_prompt = EXTRACTION_PROMPT.replace(
            "{current_info}", current_info_str
        ).replace(
            "{user_message}", user_message
        )
        
        # Query LLM with empty message history (just extraction task)
        extraction_messages = []
        
        try:
            response = await self.llm.query(extraction_messages, extraction_prompt)
            
            # Try to parse JSON response
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            response = response.strip()
            
            extracted_data = json.loads(response)
            return extracted_data
            
        except json.JSONDecodeError as e:
            print(f"⚠️ Failed to parse LLM extraction response: {e}")
            print(f"Response was: {response}")
            return {}
        except Exception as e:
            print(f"⚠️ Error in LLM extraction: {e}")
            return {}
    
    async def process_message(
        self, 
        user_message: str, 
        candidate_info: Dict, 
        stage: ConversationStage, 
        messages: List[Dict]
    ) -> Tuple[str, ConversationStage, Dict]:
        """
        Process user input, extract data, generate response.
        
        Args:
            user_message: User's input message
            candidate_info: Dictionary of collected candidate information
            stage: Current conversation stage
            messages: List of conversation messages
            
        Returns:
            Tuple of (bot_response, next_stage, updated_candidate_info)
        """
        
        # 1. Extract structured data using LLM
        extracted_data = await self._extract_with_llm(user_message, candidate_info)
        
        # 2. Update candidate_info with extracted data
        extracted_info = []
        for field, value in extracted_data.items():
            if field == "tech_stack" and isinstance(value, list):
                # Merge tech stack with existing
                if candidate_info.get("tech_stack"):
                    existing = set(candidate_info["tech_stack"])
                    existing.update(value)
                    candidate_info["tech_stack"] = list(existing)
                else:
                    candidate_info["tech_stack"] = value
                extracted_info.append(f"tech stack: {', '.join(value)}")
            elif field == "experience_years":
                # Special handling for experience_years: allow 0 and update even if exists
                if value is not None and candidate_info.get(field) is None:
                    candidate_info[field] = value
                    if value == 0:
                        extracted_info.append("experience: Fresher (0 years)")
                    else:
                        extracted_info.append(f"experience: {value} years")
            elif value and not candidate_info.get(field):
                # Only update if field doesn't already exist
                candidate_info[field] = value
                # Format for display
                extracted_info.append(f"{field}: {value}")
        
        # 3. Add extraction context to user message for AI awareness
        enhanced_message = user_message
        if extracted_info and stage == ConversationStage.COLLECT_INFO:
            extraction_note = f"\n[System note: Extracted from user message: {'; '.join(extracted_info)}]"
            enhanced_message = user_message + extraction_note
        
        # 4. Check for exit keywords
        exit_keywords = ["bye", "quit", "exit", "done", "thank you", "finish", "goodbye", "end"]
        if any(kw in user_message.lower().split() for kw in exit_keywords):
            name = candidate_info.get("name", "")
            return (
                f"Thank you{', ' + name if name else ''} for your time! Our team will review your responses within 48 hours. We appreciate your interest. Good luck!",
                ConversationStage.CLOSING,
                candidate_info
            )
        
        # 5. Get system prompt for current stage (with updated candidate_info)
        system_prompt = get_system_prompt(stage, candidate_info)
        
        # 6. Query LLM with enhanced message
        messages.append({"role": "user", "content": enhanced_message})
        response = await self.llm.query(messages, system_prompt)
        messages.append({"role": "assistant", "content": response})
        
        # 7. Determine next stage
        next_stage = self._determine_next_stage(stage, candidate_info)
        
        return response, next_stage, candidate_info
    
    def _determine_next_stage(
        self, 
        current_stage: ConversationStage, 
        candidate_info: Dict
    ) -> ConversationStage:
        """
        Progress conversation based on data collected.
        
        Args:
            current_stage: Current conversation stage
            candidate_info: Dictionary of collected candidate information
            
        Returns:
            Next conversation stage
        """
        if current_stage == ConversationStage.GREETING:
            return ConversationStage.COLLECT_INFO
        
        elif current_stage == ConversationStage.COLLECT_INFO:
            # Check if all 7 fields collected (handle experience_years=0 as valid)
            required = ["name", "email", "phone", "experience_years", "position", "location", "tech_stack"]
            collected = []
            for field in required:
                value = candidate_info.get(field)
                # Special case: experience_years can be 0 (fresher)
                if field == "experience_years":
                    if value is not None:
                        collected.append(field)
                elif value:
                    collected.append(field)
            
            # Need all fields to progress
            if len(collected) == len(required):
                return ConversationStage.TECHNICAL_ASSESSMENT
            
            return ConversationStage.COLLECT_INFO
        
        elif current_stage == ConversationStage.TECHNICAL_ASSESSMENT:
            # Stay in technical assessment until user exits
            return ConversationStage.TECHNICAL_ASSESSMENT
        
        return current_stage
    
    def get_collected_fields(self, candidate_info: Dict) -> List[str]:
        """
        Get list of collected fields.
        
        Args:
            candidate_info: Dictionary of candidate information
            
        Returns:
            List of field names that have been collected
        """
        collected = []
        for k, v in candidate_info.items():
            # Special case: experience_years can be 0 (fresher)
            if k == "experience_years":
                if v is not None:
                    collected.append(k)
            elif v:
                collected.append(k)
        return collected
    
    def get_missing_fields(self, candidate_info: Dict) -> List[str]:
        """
        Get list of missing fields.
        
        Args:
            candidate_info: Dictionary of candidate information
            
        Returns:
            List of field names that are still missing
        """
        required = ["name", "email", "phone", "experience_years", "position", "location", "tech_stack"]
        missing = []
        for field in required:
            value = candidate_info.get(field)
            # Special case: experience_years can be 0 (fresher)
            if field == "experience_years":
                if value is None:
                    missing.append(field)
            elif not value:
                missing.append(field)
        return missing
