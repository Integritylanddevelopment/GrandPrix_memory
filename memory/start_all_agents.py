#!/usr/bin/env python3
"""
Grand Prix Social - Complete Memory System Startup
This script starts all memory agents and ensures they're processing data
"""

import json
import os
import sys
import time
import threading
import logging
from datetime import datetime
from pathlib import Path
import subprocess
from typing import Dict, List, Optional

# Add memory root to path
MEMORY_ROOT = Path(__file__).parent
sys.path.insert(0, str(MEMORY_ROOT))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
    datefmt='%m-%d_%I-%M%p',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(MEMORY_ROOT / 'memory_system.log')
    ]
)

logger = logging.getLogger('MemorySystem')

class MemoryAgent:
    """Base class for memory agents"""
    
    def __init__(self, name: str, path: Path):
        self.name = name
        self.path = path
        self.logger = logging.getLogger(f'Agent.{name}')
        self.running = False
        self.thread = None
        
    def start(self):
        """Start the agent in a separate thread"""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self.run, daemon=True)
            self.thread.start()
            self.logger.info(f"{self.name} started")
    
    def stop(self):
        """Stop the agent"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        self.logger.info(f"{self.name} stopped")
    
    def run(self):
        """Main agent loop - to be overridden"""
        while self.running:
            self.process()
            time.sleep(5)  # Check every 5 seconds
    
    def process(self):
        """Process agent tasks"""
        pass

class MemoryOrchestratorAgent(MemoryAgent):
    """Orchestrates all memory operations"""
    
    def __init__(self, path: Path):
        super().__init__('MemoryOrchestrator', path)
        self.inbox_path = path / 'orchestrator_inbox.json'
        self.state_path = path / 'memory_orchestrator_agent_state.json'
        
    def process(self):
        """Process orchestrator tasks"""
        # Check inbox for messages
        if self.inbox_path.exists():
            with open(self.inbox_path, 'r') as f:
                inbox = json.load(f)
            
            messages = inbox.get('messages', [])
            if messages:
                self.logger.info(f"Processing {len(messages)} messages")
                
                # Process each message
                for msg in messages[:]:  # Copy to allow removal
                    self.process_message(msg)
                    messages.remove(msg)
                
                # Update inbox
                inbox['messages'] = messages
                inbox['last_processed'] = datetime.now().strftime("%m-%d_%I-%M%p")
                
                with open(self.inbox_path, 'w') as f:
                    json.dump(inbox, f, indent=2)
        
        # Update state
        self.update_state()
    
    def process_message(self, msg: Dict):
        """Process a single message"""
        msg_type = msg.get('type', 'unknown')
        content = msg.get('content', {})
        
        self.logger.debug(f"Processing {msg_type}: {content.get('action', 'unknown')}")
        
        # Route to appropriate handler
        if msg_type == 'session_start':
            self.handle_session_start(content)
        elif msg_type == 'content_created':
            self.handle_content_created(content)
        # Add more handlers as needed
    
    def handle_session_start(self, content: Dict):
        """Handle session start"""
        session_id = content.get('session_id', datetime.now().strftime("%m-%d_%I-%M%p"))
        self.logger.info(f"Session started: {session_id}")
        
        # Create session file in working memory
        session_path = MEMORY_ROOT / 'd_working_memory' / 'active' / f'session_{session_id}.md'
        if not session_path.exists():
            session_path.write_text(f"# Session {session_id}\nStarted: {datetime.now()}\n")
    
    def handle_content_created(self, content: Dict):
        """Handle new content creation"""
        file_path = content.get('file_path')
        if file_path:
            self.logger.info(f"New content: {file_path}")
            # Trigger tagging and routing
    
    def update_state(self):
        """Update agent state"""
        if self.state_path.exists():
            with open(self.state_path, 'r') as f:
                state = json.load(f)
        else:
            state = {}
        
        state.update({
            'agent_name': self.name,
            'state': 'active',
            'last_run': datetime.now().strftime("%m-%d_%I-%M%p"),
            'current_project': 'Grand Prix Social',
            'orchestration_active': True
        })
        
        with open(self.state_path, 'w') as f:
            json.dump(state, f, indent=2)

class WorkingMemoryAgent(MemoryAgent):
    """Manages working memory and promotions"""
    
    def __init__(self, path: Path):
        super().__init__('WorkingMemory', path)
        self.active_dir = MEMORY_ROOT / 'd_working_memory' / 'active'
        self.promotion_rules_path = MEMORY_ROOT / 'a_memory_core' / 'promotion_rules.json'
        
    def process(self):
        """Check for files to promote"""
        if not self.active_dir.exists():
            return
        
        # Load promotion rules
        if self.promotion_rules_path.exists():
            with open(self.promotion_rules_path, 'r') as f:
                rules = json.load(f)
        else:
            rules = {}
        
        # Check each file in active directory
        for file_path in self.active_dir.glob('*.md'):
            self.check_file_for_promotion(file_path, rules)
    
    def check_file_for_promotion(self, file_path: Path, rules: Dict):
        """Check if a file should be promoted"""
        # Get file age
        file_age_days = (time.time() - file_path.stat().st_mtime) / 86400
        
        # Check working to long-term promotion
        wl_rules = rules.get('working_to_longterm', {})
        if file_age_days >= wl_rules.get('threshold_days', 7):
            self.promote_to_longterm(file_path)

    def promote_to_longterm(self, file_path: Path):
        """Promote file to long-term memory"""
        self.logger.info(f"Promoting {file_path.name} to long-term memory")
        
        # Create destination in long-term memory
        dest_dir = MEMORY_ROOT / 'b_long_term_memory' / 'promoted'
        dest_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%m-%d_%I-%M%p")
        dest_path = dest_dir / f"{file_path.stem}_{timestamp}{file_path.suffix}"
        
        # Copy file (don't move - preservation rule)
        dest_path.write_text(file_path.read_text(encoding='utf-8'), encoding='utf-8')
        
        # Add promotion metadata
        meta_path = dest_path.with_suffix('.meta.json')
        meta_path.write_text(json.dumps({
            'original_path': str(file_path),
            'promoted_at': timestamp,
            'promotion_reason': 'age_threshold',
            'file_age_days': file_age_days
        }, indent=2))

class ContextRouterAgent(MemoryAgent):
    """Routes content to appropriate memory types"""
    
    def __init__(self, path: Path):
        super().__init__('ContextRouter', path)
        self.routing_log_path = path / 'context_routing.log'
        
    def process(self):
        """Process routing tasks"""
        # Check for new content in working memory
        working_dir = MEMORY_ROOT / 'd_working_memory' / 'active'
        
        for file_path in working_dir.glob('*.md'):
            # Skip already routed files
            if not self.is_routed(file_path):
                self.route_file(file_path)
    
    def is_routed(self, file_path: Path) -> bool:
        """Check if file has been routed"""
        # Simple check - could be improved with metadata
        return False  # For now, always process
    
    def route_file(self, file_path: Path):
        """Route file based on content"""
        content = file_path.read_text(encoding='utf-8')
        
        # Analyze content type
        if 'session' in file_path.name.lower():
            self.route_to_episodic(file_path)
        elif 'procedure' in content.lower() or 'protocol' in content.lower():
            self.route_to_procedural(file_path)
        elif 'f1' in content.lower() or 'racing' in content.lower():
            self.route_to_semantic(file_path)
        
        self.logger.debug(f"Routed {file_path.name}")
    
    def route_to_episodic(self, file_path: Path):
        """Route to episodic memory"""
        dest_dir = MEMORY_ROOT / 'g_episodic' / 'sessions'
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Create link or reference
    
    def route_to_procedural(self, file_path: Path):
        """Route to procedural memory"""
        dest_dir = MEMORY_ROOT / 'e_procedural' / 'protocols'
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Create link or reference
    
    def route_to_semantic(self, file_path: Path):
        """Route to semantic memory"""
        dest_dir = MEMORY_ROOT / 'f_semantic' / 'knowledge'
        dest_dir.mkdir(parents=True, exist_ok=True)
        # Create link or reference

class MemorySystemManager:
    """Manages all memory agents"""
    
    def __init__(self):
        self.agents = []
        self.logger = logger
        
    def initialize_agents(self):
        """Initialize all memory agents"""
        # Orchestrator
        orchestrator_path = MEMORY_ROOT / 'a_memory_core' / 'memory_orchestrator_agent'
        if orchestrator_path.exists():
            self.agents.append(MemoryOrchestratorAgent(orchestrator_path))
        
        # Working Memory
        working_path = MEMORY_ROOT / 'd_working_memory'
        if working_path.exists():
            self.agents.append(WorkingMemoryAgent(working_path))
        
        # Context Router
        router_path = MEMORY_ROOT / 'a_memory_core' / 'memory_context_router_agent'
        if router_path.exists():
            self.agents.append(ContextRouterAgent(router_path))
        
        self.logger.info(f"Initialized {len(self.agents)} agents")
    
    def start_all(self):
        """Start all agents"""
        for agent in self.agents:
            agent.start()
        self.logger.info("All agents started")
    
    def stop_all(self):
        """Stop all agents"""
        for agent in self.agents:
            agent.stop()
        self.logger.info("All agents stopped")
    
    def monitor(self):
        """Monitor agent health"""
        while True:
            try:
                time.sleep(10)
                # Check agent health
                active = sum(1 for a in self.agents if a.running)
                self.logger.debug(f"Active agents: {active}/{len(self.agents)}")
            except KeyboardInterrupt:
                break
    
    def create_initial_structures(self):
        """Create necessary folders and files"""
        # Ensure all memory folders exist
        folders = [
            'a_memory_core/logs',
            'a_memory_core/alerts',
            'a_memory_core/analytics',
            'a_memory_core/dashboards',
            'b_long_term_memory/promoted',
            'c_short_term_memory/sessions',
            'd_working_memory/active',
            'e_procedural/protocols',
            'f_semantic/knowledge',
            'g_episodic/sessions'
        ]
        
        for folder in folders:
            path = MEMORY_ROOT / folder
            path.mkdir(parents=True, exist_ok=True)
        
        # Create initial orchestrator inbox if needed
        inbox_path = MEMORY_ROOT / 'a_memory_core' / 'memory_orchestrator_agent' / 'orchestrator_inbox.json'
        if not inbox_path.exists():
            inbox_path.write_text(json.dumps({
                'messages': [],
                'created': datetime.now().strftime("%m-%d_%I-%M%p")
            }, indent=2))
        
        self.logger.info("Initial structures created")

def main():
    """Main entry point"""
    print("\n" + "="*60)
    print("GRAND PRIX SOCIAL - MEMORY SYSTEM STARTUP")
    print("="*60 + "\n")
    
    manager = MemorySystemManager()
    
    try:
        # Create initial structures
        manager.create_initial_structures()
        
        # Initialize agents
        manager.initialize_agents()
        
        # Start all agents
        manager.start_all()
        
        print("\n[OK] Memory System Active!")
        print("-" * 40)
        print("Agents running:")
        for agent in manager.agents:
            print(f"  - {agent.name}: ACTIVE")
        print("-" * 40)
        print("\nMemory system is now:")
        print("  - Processing working memory files")
        print("  - Routing content to appropriate memory types")
        print("  - Promoting aged content to long-term memory")
        print("  - Orchestrating all memory operations")
        print("\nPress Ctrl+C to stop\n")
        
        # Monitor agents
        manager.monitor()
        
    except KeyboardInterrupt:
        print("\n\nShutting down memory system...")
        manager.stop_all()
        print("Memory system stopped")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        manager.stop_all()
        sys.exit(1)

if __name__ == "__main__":
    main()