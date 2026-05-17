# app/services/rl_planner.py
"""
Production-Ready Reinforcement Learning Planner

Enhanced features:
- Multi-armed bandit for action selection
- Q-learning with experience replay
- Priority-based planning
- Context-aware action selection
- Adaptive learning rates
- Plan quality scoring
- Integration with all parsers
"""

import random
import numpy as np
from typing import Dict, List, Any, Tuple, Optional
from collections import defaultdict, deque
import json
from pathlib import Path

from app.services.reflection import reflection_service

import logging
logger = logging.getLogger("RLPlanner")
logging.basicConfig(level=logging.INFO)


class ExperienceReplay:
    """Experience replay buffer for better learning"""
    
    def __init__(self, max_size: int = 1000):
        self.buffer = deque(maxlen=max_size)
    
    def add(self, state: str, action: str, reward: float, next_state: str):
        """Add experience to buffer"""
        self.buffer.append((state, action, reward, next_state))
    
    def sample(self, batch_size: int = 32) -> List[Tuple]:
        """Sample random batch from buffer"""
        if len(self.buffer) < batch_size:
            return list(self.buffer)
        return random.sample(self.buffer, batch_size)
    
    def size(self) -> int:
        """Get buffer size"""
        return len(self.buffer)


class RLPlannerService:
    """
    Advanced RL-based planning service with:
    - Q-learning for action selection
    - Experience replay
    - Multi-armed bandit
    - Context-aware planning
    """
    
    def __init__(self, model_path: str = "models/rl_planner"):
        self.model_path = Path(model_path)
        self.model_path.mkdir(parents=True, exist_ok=True)
        
        # Q-table for Q-learning
        self.q_table = {}
        
        # Hyperparameters
        self.alpha = 0.3  # Learning rate
        self.gamma = 0.9  # Discount factor
        self.epsilon = 0.15  # Exploration rate
        self.epsilon_decay = 0.995  # Decay exploration over time
        self.epsilon_min = 0.05
        
        # Experience replay
        self.replay_buffer = ExperienceReplay(max_size=1000)
        
        # Action space - expanded for all parsers
        self.actions = [
            # Core analysis
            "dependency_analysis",
            "impact_analysis",
            "controller_flow",
            "architecture_overview",
            
            # Code actions
            "refactor_suggestion",
            "test_generation",
            "static_analysis",
            
            # Documentation
            "doc_generation",
            "swagger_generation",
            "api_documentation",
            
            # Quality & Security
            "metrics_analysis",
            "security_audit",
            "code_quality_check",
            
            # Database
            "database_schema_analysis",
            "migration_planning",
            "query_optimization",
            
            # Configuration
            "config_validation",
            "secret_detection",
            "dependency_update",
            
            # Memory & Context
            "memory_retrieval",
            "context_enrichment"
        ]
        
        # Action priorities based on common patterns
        self.action_priorities = {
            "security_audit": 10,
            "dependency_analysis": 9,
            "impact_analysis": 8,
            "architecture_overview": 7,
            "code_quality_check": 6,
            "controller_flow": 5,
            "doc_generation": 4,
            "test_generation": 4,
            "refactor_suggestion": 3,
            "metrics_analysis": 2,
        }
        
        # Action prerequisites (some actions should come before others)
        self.action_prerequisites = {
            "refactor_suggestion": ["static_analysis", "code_quality_check"],
            "test_generation": ["dependency_analysis"],
            "migration_planning": ["database_schema_analysis"],
            "dependency_update": ["dependency_analysis"],
        }
        
        # Load saved model if exists
        self._load_model()
    
    def _load_model(self):
        """Load Q-table from disk"""
        q_table_path = self.model_path / "q_table.json"
        
        if q_table_path.exists():
            try:
                with open(q_table_path, 'r') as f:
                    saved_data = json.load(f)
                    self.q_table = {eval(k): v for k, v in saved_data.items()}
                logger.info(f"Loaded Q-table with {len(self.q_table)} entries")
            except Exception as e:
                logger.warning(f"Could not load Q-table: {e}")
    
    def _save_model(self):
        """Save Q-table to disk"""
        q_table_path = self.model_path / "q_table.json"
        
        try:
            # Convert tuple keys to strings for JSON
            serializable_q = {str(k): v for k, v in self.q_table.items()}
            
            with open(q_table_path, 'w') as f:
                json.dump(serializable_q, f, indent=2)
            
            logger.debug(f"Saved Q-table with {len(self.q_table)} entries")
        except Exception as e:
            logger.error(f"Error saving Q-table: {e}")
    
    def state_hash(self, state: Dict[str, Any]) -> str:
        """
        Create compact state representation.
        State space: ~13 intents × 5 graph sizes × 5 gnn levels × 5 arch scores = ~1,625 states
        """
        features = []
        
        # 1. Intent (13 discrete values)
        intent = state.get("intent", "general")
        features.append(intent)
        
        # 2. Graph size (5 buckets: tiny, small, medium, large, huge)
        graph = state.get("graph_result", {})
        graph_size = len(graph) if graph else 0
        
        if graph_size == 0:
            size_bucket = "empty"
        elif graph_size < 10:
            size_bucket = "tiny"
        elif graph_size < 50:
            size_bucket = "small"
        elif graph_size < 200:
            size_bucket = "medium"
        elif graph_size < 500:
            size_bucket = "large"
        else:
            size_bucket = "huge"
        
        features.append(size_bucket)
        
        # 3. GNN quality (5 buckets: none, low, med, high, very_high)
        gnn = state.get("gnn_embedding", {})
        if not gnn:
            gnn_bucket = "none"
        else:
            import numpy as np
            magnitudes = [np.linalg.norm(emb) if isinstance(emb, list) else 0 
                        for emb in gnn.values()]
            avg_magnitude = np.mean(magnitudes) if magnitudes else 0
            
            # Clip to reasonable range [0, 10] and bucket
            avg_magnitude = min(max(avg_magnitude, 0), 10)
            
            if avg_magnitude < 2:
                gnn_bucket = "low"
            elif avg_magnitude < 5:
                gnn_bucket = "med"
            elif avg_magnitude < 8:
                gnn_bucket = "high"
            else:
                gnn_bucket = "very_high"
        
        features.append(gnn_bucket)
        
        # 4. Architecture score (5 buckets)
        validation = state.get("architecture_validation", {})
        score = validation.get("overall_score", 100)
        
        if score >= 90:
            arch_bucket = "excellent"
        elif score >= 75:
            arch_bucket = "good"
        elif score >= 60:
            arch_bucket = "fair"
        elif score >= 40:
            arch_bucket = "poor"
        else:
            arch_bucket = "critical"
        
        features.append(arch_bucket)
        
        return ":".join(features)

    def prune_q_table(self, max_entries: int = 10000):
        """
        Prune Q-table to prevent unbounded growth.
        Keeps high-value states and recent states.
        """
        if len(self.q_table) <= max_entries:
            return
        
        # Sort by Q-value
        sorted_entries = sorted(
            self.q_table.items(),
            key=lambda x: abs(x[1]),  # Keep high absolute value states
            reverse=True
        )
        
        # Keep top entries
        self.q_table = dict(sorted_entries[:max_entries])
        
        logger.info(f"Pruned Q-table to {max_entries} entries")
    
    def select_action(self, state_hash: str, available_actions: List[str]) -> str:
        """
        Select action using epsilon-greedy policy with priority boost.
        """
        # Epsilon-greedy exploration
        if random.random() < self.epsilon:
            # Explore: random action with priority bias
            return self._select_priority_action(available_actions)
        else:
            # Exploit: best Q-value action
            q_values = [
                self.q_table.get((state_hash, action), 0) 
                for action in available_actions
            ]
            
            if max(q_values) > 0:
                # Use Q-values
                best_action_idx = np.argmax(q_values)
                return available_actions[best_action_idx]
            else:
                # Fallback to priority
                return self._select_priority_action(available_actions)
    
    def _select_priority_action(self, actions: List[str]) -> str:
        """Select action based on priority"""
        # Weight by priority
        priorities = [self.action_priorities.get(a, 1) for a in actions]
        total = sum(priorities)
        
        if total > 0:
            probs = [p/total for p in priorities]
            return np.random.choice(actions, p=probs)
        else:
            return random.choice(actions)
    
    def update_q_value(self, state_hash: str, action: str, reward: float, 
                      next_state_hash: str):
        """
        Update Q-value using Q-learning update rule.
        """
        # Current Q-value
        current_q = self.q_table.get((state_hash, action), 0)
        
        # Max Q-value for next state
        next_q_values = [
            self.q_table.get((next_state_hash, a), 0) 
            for a in self.actions
        ]
        max_next_q = max(next_q_values) if next_q_values else 0
        
        # Q-learning update
        new_q = current_q + self.alpha * (reward + self.gamma * max_next_q - current_q)
        
        self.q_table[(state_hash, action)] = new_q
        
        # Add to replay buffer
        self.replay_buffer.add(state_hash, action, reward, next_state_hash)
    
    def learn_from_replay(self, batch_size: int = 32):
        """
        Learn from experience replay buffer.
        """
        if self.replay_buffer.size() < batch_size:
            return
        
        # Sample batch
        batch = self.replay_buffer.sample(batch_size)
        
        for state, action, reward, next_state in batch:
            self.update_q_value(state, action, reward, next_state)
    
    async def plan(self, state: Dict[str, Any], max_actions: int = 8) -> List[str]:
        """
        Create action plan using RL policy.
        
        Args:
            state: Current copilot state
            max_actions: Maximum number of actions in plan
        
        Returns:
            List of actions to execute
        """
        state_hash = self.state_hash(state)
        plan = []
        executed_actions = set()
        available_actions = self.actions.copy()
        
        logger.info(f"Planning for state: {state_hash}")
        
        # Build plan iteratively
        for step in range(max_actions):
            # Filter available actions
            valid_actions = [
                a for a in available_actions 
                if a not in executed_actions
                and self._prerequisites_met(a, executed_actions)
            ]
            
            if not valid_actions:
                break
            
            # Select action
            action = self.select_action(state_hash, valid_actions)
            
            # Get reward (from reflection service or estimate)
            reward = reflection_service.get_reward(
                state.get("question", ""),
                action
            )
            
            # Update Q-value
            next_state_hash = f"{state_hash}::{action}"
            self.update_q_value(state_hash, action, reward, next_state_hash)
            
            # Add to plan
            plan.append(action)
            executed_actions.add(action)
            
            # Update state for next iteration
            state_hash = next_state_hash
            
            # Stop if we got a high-reward action
            if reward > 0.8:
                logger.debug(f"High reward action {action} ({reward}), completing plan")
                break
        
        # Learn from experience
        self.learn_from_replay()
        
        # Decay epsilon
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        
        # Save model periodically
        if random.random() < 0.1:  # 10% of the time
            self._save_model()
        
        # Remove duplicates while preserving order
        plan = list(dict.fromkeys(plan))
        
        logger.info(f"Generated plan with {len(plan)} actions: {plan}")
        
        return plan
    
    def _prerequisites_met(self, action: str, executed: set) -> bool:
        """Check if action prerequisites are met"""
        prereqs = self.action_prerequisites.get(action, [])
        return all(p in executed for p in prereqs)
    
    def get_plan_quality_score(self, plan: List[str], state: Dict[str, Any]) -> float:
        """
        Score the quality of a plan.
        
        Returns:
            Score between 0 and 1
        """
        if not plan:
            return 0.0
        
        score = 0.0
        
        # Reward plan diversity
        score += len(set(plan)) / len(self.actions) * 0.3
        
        # Reward intent alignment
        intent = state.get("intent", "general")
        if intent in plan[0] if plan else False:
            score += 0.3
        
        # Reward prerequisite satisfaction
        valid_order = all(
            self._prerequisites_met(plan[i], set(plan[:i]))
            for i in range(len(plan))
        )
        if valid_order:
            score += 0.2
        
        # Reward high-priority actions
        priority_score = sum(
            self.action_priorities.get(a, 0) 
            for a in plan
        ) / (max(self.action_priorities.values()) * len(plan))
        score += priority_score * 0.2
        
        return min(1.0, score)
    
    def explain_plan(self, plan: List[str]) -> Dict[str, Any]:
        """
        Generate explanation for why this plan was selected.
        """
        explanations = {
            action: {
                'priority': self.action_priorities.get(action, 1),
                'prerequisites': self.action_prerequisites.get(action, []),
                'q_value': max([
                    self.q_table.get((s, action), 0) 
                    for s in self.q_table.keys() 
                    if s[1] == action
                ], default=0)
            }
            for action in plan
        }
        
        return {
            'plan': plan,
            'quality_score': self.get_plan_quality_score(plan, {}),
            'action_details': explanations,
            'total_q_learned': len(self.q_table),
            'exploration_rate': self.epsilon
        }


# Singleton instance
rl_planner_service = RLPlannerService()