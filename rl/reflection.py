# app/services/reflection.py
"""
Production-Ready Reflection Service

Enhanced features:
- Multi-dimensional reward calculation
- Conversation history tracking
- Performance metrics
- Quality scoring
- Feedback loop integration
- Learning from past interactions
"""

import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from collections import defaultdict, deque
import json
from pathlib import Path

logger = logging.getLogger("Reflection")
logging.basicConfig(level=logging.INFO)


class ReflectionService:
    """
    Comprehensive reflection and learning service
    """
    
    def __init__(self, storage_path: str = "data/reflection"):
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # In-memory stores
        self.conversation_history = deque(maxlen=100)
        self.gnn_runs = {}
        self.action_rewards = defaultdict(list)
        self.plan_outcomes = []
        
        # Performance metrics
        self.metrics = {
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0,
            'average_quality': 0.0,
            'average_response_time': 0.0
        }
        
        # Quality thresholds
        self.quality_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'fair': 0.5,
            'poor': 0.3
        }
        
        # Load historical data
        self._load_history()
    
    def _load_history(self):
        """Load historical reflection data"""
        history_file = self.storage_path / "history.json"
        
        if history_file.exists():
            try:
                with open(history_file, 'r') as f:
                    data = json.load(f)
                    self.metrics = data.get('metrics', self.metrics)
                    
                    # Load recent conversations
                    recent = data.get('recent_conversations', [])
                    for conv in recent[-100:]:
                        self.conversation_history.append(conv)
                    
                    logger.info(f"Loaded {len(self.conversation_history)} historical conversations")
            except Exception as e:
                logger.warning(f"Could not load history: {e}")
    
    def _save_history(self):
        """Save reflection history to disk"""
        history_file = self.storage_path / "history.json"
        
        try:
            data = {
                'metrics': self.metrics,
                'recent_conversations': list(self.conversation_history)[-100:],
                'last_updated': datetime.now().isoformat()
            }
            
            with open(history_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            logger.debug("Saved reflection history")
        except Exception as e:
            logger.error(f"Error saving history: {e}")
    
    # =========================================================
    # Core Reflection Functions
    # =========================================================
    
    def store_run(self, state: Dict[str, Any]):
        """
        Store a complete copilot run for reflection.
        """
        run_data = {
            'timestamp': datetime.now().isoformat(),
            'question': state.get('question', ''),
            'intent': state.get('intent', ''),
            'final_answer': state.get('final_answer', ''),
            'rl_plan': state.get('rl_plan', []),
            'validation': state.get('architecture_validation', {}),
            'quality_score': self._calculate_quality_score(state)
        }
        
        self.conversation_history.append(run_data)
        self.metrics['total_runs'] += 1
        
        # Update success/failure
        if run_data['quality_score'] > self.quality_thresholds['good']:
            self.metrics['successful_runs'] += 1
        elif run_data['quality_score'] < self.quality_thresholds['poor']:
            self.metrics['failed_runs'] += 1
        
        # Update average quality
        total_quality = sum(r.get('quality_score', 0) for r in self.conversation_history)
        self.metrics['average_quality'] = total_quality / len(self.conversation_history)
        
        # Periodic save
        if self.metrics['total_runs'] % 10 == 0:
            self._save_history()
        
        logger.info(f"Stored run with quality score: {run_data['quality_score']:.2f}")
    
    def store_gnn_run(self, question: str, embeddings: Dict[str, Any]):
        """
        Store GNN embeddings for a question.
        """
        self.gnn_runs[question] = {
            'timestamp': datetime.now().isoformat(),
            'embeddings': embeddings,
            'num_nodes': len(embeddings)
        }
        
        logger.debug(f"Stored GNN run for: {question[:50]}...")
    
    def store_action_feedback(self, action: str, reward: float, context: str = ""):
        """
        Store feedback for a specific action.
        """
        self.action_rewards[action].append({
            'reward': reward,
            'context': context,
            'timestamp': datetime.now().isoformat()
        })
        
        logger.debug(f"Stored feedback for action '{action}': reward={reward}")
    
    # =========================================================
    # Reward Calculation
    # =========================================================
    
    def get_reward(self, question: str, action: str) -> float:
        """
        Calculate reward for an action in context of a question.
        
        Uses multiple factors:
        - Historical performance of action
        - Intent alignment
        - Context relevance
        - Recent success rate
        """
        reward = 0.5  # Base reward
        
        # Factor 1: Historical performance
        if action in self.action_rewards:
            recent_rewards = [
                r['reward'] 
                for r in self.action_rewards[action][-10:]
            ]
            if recent_rewards:
                historical_avg = sum(recent_rewards) / len(recent_rewards)
                reward += (historical_avg - 0.5) * 0.3  # Weight: 0.3
        
        # Factor 2: Intent alignment
        question_lower = question.lower()
        action_keywords = self._get_action_keywords(action)
        
        keyword_matches = sum(1 for kw in action_keywords if kw in question_lower)
        if action_keywords:
            intent_alignment = keyword_matches / len(action_keywords)
            reward += intent_alignment * 0.4  # Weight: 0.4
        
        # Factor 3: Recent success with similar questions
        similar_runs = self._find_similar_runs(question)
        if similar_runs:
            # Check if this action was successful in similar runs
            action_success_rate = sum(
                1 for run in similar_runs 
                if action in run.get('rl_plan', []) 
                and run.get('quality_score', 0) > self.quality_thresholds['good']
            ) / len(similar_runs)
            
            reward += action_success_rate * 0.3  # Weight: 0.3
        
        # Normalize to [0, 1]
        reward = max(0.0, min(1.0, reward))
        
        return reward
    
    def _get_action_keywords(self, action: str) -> List[str]:
        """Get keywords associated with an action"""
        keyword_map = {
            'dependency_analysis': ['dependency', 'depend', 'import', 'require'],
            'impact_analysis': ['impact', 'affect', 'change', 'break'],
            'controller_flow': ['controller', 'endpoint', 'api', 'route', 'request'],
            'architecture_overview': ['architecture', 'structure', 'design', 'pattern'],
            'refactor_suggestion': ['refactor', 'improve', 'optimize', 'clean'],
            'test_generation': ['test', 'testing', 'unit', 'coverage'],
            'doc_generation': ['document', 'documentation', 'readme', 'doc'],
            'static_analysis': ['analysis', 'analyze', 'check', 'lint'],
            'swagger_generation': ['swagger', 'openapi', 'api spec'],
            'metrics_analysis': ['metrics', 'measure', 'stats', 'performance'],
            'security_audit': ['security', 'secure', 'vulnerability', 'auth'],
            'code_quality_check': ['quality', 'complexity', 'smell', 'clean code'],
            'database_schema_analysis': ['database', 'schema', 'table', 'sql'],
            'migration_planning': ['migration', 'migrate', 'flyway', 'liquibase'],
            'query_optimization': ['query', 'optimization', 'performance', 'sql'],
            'config_validation': ['config', 'configuration', 'properties', 'settings'],
            'secret_detection': ['secret', 'password', 'key', 'credential'],
            'memory_retrieval': ['memory', 'remember', 'previous', 'history'],
        }
        
        return keyword_map.get(action, [])
    
    def _find_similar_runs(self, question: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Find similar historical runs"""
        question_lower = question.lower()
        question_words = set(question_lower.split())
        
        similarities = []
        for run in self.conversation_history:
            run_question = run.get('question', '').lower()
            run_words = set(run_question.split())
            
            # Simple word overlap similarity
            if run_words and question_words:
                overlap = len(question_words & run_words)
                total = len(question_words | run_words)
                similarity = overlap / total if total > 0 else 0
                
                similarities.append((run, similarity))
        
        # Sort by similarity
        similarities.sort(key=lambda x: x[1], reverse=True)
        
        return [run for run, sim in similarities[:top_k] if sim > 0.2]
    
    # =========================================================
    # Quality Assessment
    # =========================================================
    
    def _calculate_quality_score(self, state: Dict[str, Any]) -> float:
        """
        Calculate overall quality score for a copilot run.
        
        Factors:
        - Answer completeness
        - Answer relevance
        - Validation results
        - Execution time
        """
        score = 0.0
        
        # Factor 1: Answer completeness (40%)
        answer = state.get('final_answer', '')
        if answer:
            if len(answer) > 200:
                score += 0.4
            elif len(answer) > 100:
                score += 0.3
            elif len(answer) > 50:
                score += 0.2
            else:
                score += 0.1
        
        # Factor 2: Validation score (30%)
        validation = state.get('architecture_validation', {})
        if validation:
            arch_score = validation.get('overall_score', 50)
            score += (arch_score / 100) * 0.3
        
        # Factor 3: Plan execution (20%)
        plan = state.get('rl_plan', [])
        if plan and len(plan) > 0:  # Explicit check
            unique_actions = len(set(plan))
            score += min(unique_actions / 10, 1.0) * 0.2
        
        # Factor 4: No critical errors (10%)
        if 'error' not in answer.lower() and 'fail' not in answer.lower():
            score += 0.1
        
        return min(1.0, score)
    
    async def reflect_on_answer(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reflect on the LLM's answer and provide feedback.
        """
        answer = state.get("final_answer", "")
        question = state.get("question", "")
        
        feedback = {
            'completeness': self._assess_completeness(answer),
            'relevance': self._assess_relevance(question, answer),
            'actionability': self._assess_actionability(answer),
            'quality_score': self._calculate_quality_score(state),
            'suggestions': []
        }
        
        # Generate suggestions
        if feedback['completeness'] < 0.5:
            feedback['suggestions'].append("Answer is incomplete. Add more details.")
        
        if feedback['relevance'] < 0.5:
            feedback['suggestions'].append("Answer may not be relevant to the question.")
        
        if feedback['actionability'] < 0.5:
            feedback['suggestions'].append("Provide more actionable recommendations.")
        
        # Store feedback in state
        reflection_note = {
            "question": question,
            "answer_preview": answer[:200],
            "feedback": feedback,
            "timestamp": datetime.now().isoformat()
        }
        
        # Append to memory
        if "memory" not in state or not state["memory"]:
            state["memory"] = ""
        state["memory"] += f"\n\nReflection: {json.dumps(feedback, indent=2)}"
        
        logger.info(f"Reflection completed. Quality: {feedback['quality_score']:.2f}")
        
        return state
    
    def _assess_completeness(self, answer: str) -> float:
        """Assess answer completeness"""
        if not answer:
            return 0.0
        
        # Check for key components
        has_explanation = len(answer) > 100
        has_code = '```' in answer or 'code' in answer.lower()
        has_recommendation = any(word in answer.lower() for word in ['recommend', 'suggest', 'should'])
        
        score = 0.0
        if has_explanation:
            score += 0.5
        if has_code:
            score += 0.25
        if has_recommendation:
            score += 0.25
        
        return score
    
    def _assess_relevance(self, question: str, answer: str) -> float:
        """Assess answer relevance to question"""
        if not question or not answer:
            return 0.0
        
        question_words = set(question.lower().split())
        answer_words = set(answer.lower().split())
        
        # Remove common words
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for'}
        question_words -= common_words
        answer_words -= common_words
        
        if not question_words:
            return 0.5
        
        # Calculate overlap
        overlap = len(question_words & answer_words)
        relevance = overlap / len(question_words)
        
        return min(1.0, relevance)
    
    def _assess_actionability(self, answer: str) -> float:
        """Assess if answer provides actionable information"""
        if not answer:
            return 0.0
        
        # Look for actionable indicators
        actionable_keywords = [
            'should', 'can', 'must', 'need to', 'recommend',
            'suggest', 'consider', 'implement', 'refactor',
            'add', 'remove', 'update', 'fix', 'improve'
        ]
        
        answer_lower = answer.lower()
        matches = sum(1 for kw in actionable_keywords if kw in answer_lower)
        
        # Check for code examples
        has_code = '```' in answer
        
        score = min(matches / 5, 0.7)  # Up to 0.7 from keywords
        if has_code:
            score += 0.3  # Up to 0.3 from code
        
        return min(1.0, score)
    
    # =========================================================
    # Plan Reward Assignment
    # =========================================================
    
    async def reward_plan(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assign rewards to RL planner steps based on outcomes.
        """
        feedback = state.get("memory", "")
        rl_plan = state.get("rl_plan", [])
        quality_score = self._calculate_quality_score(state)
        
        rewarded_plan = []
        
        for i, action in enumerate(rl_plan):
            # Base reward from quality score
            reward = quality_score
            
            # Adjust based on position in plan
            position_weight = 1.0 - (i / len(rl_plan)) * 0.2  # Earlier actions slightly more important
            reward *= position_weight
            
            # Penalty for incomplete outcomes
            if "incomplete" in feedback.lower():
                reward -= 0.2
            
            # Penalty for errors
            if "error" in feedback.lower() or "fail" in feedback.lower():
                reward -= 0.3
            
            # Ensure reward is in [0, 1]
            reward = max(0.0, min(1.0, reward))
            
            rewarded_plan.append({
                "action": action,
                "reward": reward,
                "position": i
            })
            
            # Store feedback for future
            self.store_action_feedback(action, reward, context=state.get('question', ''))
        
        state["rl_plan"] = rewarded_plan
        
        logger.info(f"RL plan updated with rewards. Avg reward: {sum(r['reward'] for r in rewarded_plan)/len(rewarded_plan):.2f}")
        
        return state
    
    # =========================================================
    # Analytics & Insights
    # =========================================================
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        return {
            'metrics': self.metrics,
            'recent_quality': [
                r.get('quality_score', 0) 
                for r in list(self.conversation_history)[-10:]
            ],
            'top_actions': self._get_top_actions(),
            'common_intents': self._get_common_intents()
        }
    
    def _get_top_actions(self, top_k: int = 5) -> List[Tuple[str, float]]:
        """Get top-performing actions"""
        action_scores = {}
        
        for action, feedbacks in self.action_rewards.items():
            if feedbacks:
                avg_reward = sum(f['reward'] for f in feedbacks) / len(feedbacks)
                action_scores[action] = avg_reward
        
        # Sort by score
        sorted_actions = sorted(action_scores.items(), key=lambda x: x[1], reverse=True)
        
        return sorted_actions[:top_k]
    
    def _get_common_intents(self) -> Dict[str, int]:
        """Get most common intents"""
        intent_counts = defaultdict(int)
        
        for run in self.conversation_history:
            intent = run.get('intent', 'general')
            intent_counts[intent] += 1
        
        return dict(intent_counts)


# Singleton instance
reflection_service = ReflectionService()