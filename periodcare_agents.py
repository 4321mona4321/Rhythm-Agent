# periodcare_agents.py
"""
PeriodCare AI - Multi-Agent System with LLM Integration
Demonstrates: Multi-agent, LLM tools, Sessions, Memory, Observability
WITH: Desktop Push Notifications + Email + Simulated Ordering
"""

import json
import os
import statistics
import logging
import time
from dataclasses import dataclass, asdict, field
from datetime import datetime, timedelta, date
from typing import List, Dict, Optional, Any, Union
from enum import Enum
import asyncio

# ============================================================================
# PUSH NOTIFICATION SYSTEM (Desktop Notifications)
# ============================================================================

from typing import Optional, Any

class PushNotificationSystem:
    """Desktop push notifications using plyer"""
    
    def __init__(self):
        self.enabled = False
        self.notification: Optional[Any] = None  # Add type hint
        try:
            from plyer import notification
            self.notification = notification
            self.enabled = True
            print("✅ Desktop push notifications enabled")
        except ImportError:
            print("⚠️  Desktop notifications not available. Run: pip install plyer")
    
    def send_push(self, title: str, message: str, timeout: int = 10) -> bool:
        """Send desktop push notification"""
        if not self.enabled or self.notification is None:  # Add None check
            return False
        
        try:
            self.notification.notify(
                title=title,
                message=message,
                app_name="PeriodCare AI",
                timeout=timeout
            )
            return True
        except Exception as e:
            print(f"Push notification error: {e}")
            return False

# ============================================================================
# OBSERVABILITY: Logging, Tracing, Metrics
# ============================================================================

class ObservabilityService:
    """Centralized logging, tracing, and metrics collection"""
    
    def __init__(self, log_file: str = "./logs/periodcare.log"):
        log_dir = os.path.dirname(log_file)
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
        else:
            os.makedirs("./logs", exist_ok=True)
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger("PeriodCare")
        
        # Metrics storage
        self.metrics: Dict[str, Any] = {
            "agent_calls": {},
            "tool_calls": {},
            "prediction_accuracy": [],
            "response_times": []
        }
        
        # Tracing storage
        self.traces: List[Dict[str, Any]] = []
    
    def log_agent_call(self, agent_name: str, action: str, data: Optional[Dict[str, Any]] = None):
        """Log agent activity"""
        self.logger.info(f"[AGENT:{agent_name}] {action} | Data: {data or {}}")
        self.metrics["agent_calls"][agent_name] = self.metrics["agent_calls"].get(agent_name, 0) + 1
    
    def log_tool_call(self, tool_name: str, success: bool, duration: float):
        """Log tool usage"""
        self.logger.info(f"[TOOL:{tool_name}] Success:{success} Duration:{duration:.2f}s")
        if tool_name not in self.metrics["tool_calls"]:
            self.metrics["tool_calls"][tool_name] = {"success": 0, "failure": 0, "avg_duration": []}
        
        if success:
            self.metrics["tool_calls"][tool_name]["success"] += 1
        else:
            self.metrics["tool_calls"][tool_name]["failure"] += 1
        self.metrics["tool_calls"][tool_name]["avg_duration"].append(duration)
    
    def start_trace(self, trace_id: str, operation: str) -> Dict[str, Any]:
        """Start a trace for an operation"""
        trace: Dict[str, Any] = {
            "trace_id": trace_id,
            "operation": operation,
            "start_time": time.time(),
            "steps": []
        }
        self.traces.append(trace)
        return trace
    
    def add_trace_step(self, trace_id: str, step: str, data: Optional[Any] = None):
        """Add a step to a trace"""
        for trace in self.traces:
            if trace["trace_id"] == trace_id:
                trace["steps"].append({
                    "step": step,
                    "timestamp": time.time(),
                    "data": data
                })
                break
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get metrics summary"""
        tool_performance: Dict[str, Dict[str, float]] = {}
        for name, stats in self.metrics["tool_calls"].items():
            total_calls = stats["success"] + stats["failure"]
            tool_performance[name] = {
                "success_rate": (stats["success"] / total_calls * 100) if total_calls > 0 else 0,
                "avg_duration": (sum(stats["avg_duration"]) / len(stats["avg_duration"])) if stats["avg_duration"] else 0
            }
        
        return {
            "total_agent_calls": sum(self.metrics["agent_calls"].values()),
            "agent_breakdown": self.metrics["agent_calls"],
            "tool_performance": tool_performance
        }

# ============================================================================
# SESSIONS & STATE MANAGEMENT
# ============================================================================

class SessionState(Enum):
    """Session states"""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Session:
    """Session with state management"""
    session_id: str
    user_id: str
    state: SessionState = SessionState.ACTIVE
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    context: Dict[str, Any] = field(default_factory=dict)
    checkpoint: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "state": self.state.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "context": self.context,
            "checkpoint": self.checkpoint
        }

class InMemorySessionService:
    """In-memory session management with pause/resume support"""
    
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
    
    def create_session(self, user_id: str) -> Session:
        """Create a new session"""
        session_id = f"sess_{user_id}_{int(datetime.now().timestamp())}"
        session = Session(session_id=session_id, user_id=user_id)
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[Session]:
        """Retrieve a session"""
        return self.sessions.get(session_id)
    
    def update_session(self, session_id: str, context: Optional[Dict[str, Any]] = None, checkpoint: Optional[Dict[str, Any]] = None):
        """Update session context"""
        if session_id in self.sessions:
            if context:
                self.sessions[session_id].context.update(context)
            if checkpoint:
                self.sessions[session_id].checkpoint = checkpoint
            self.sessions[session_id].updated_at = datetime.now()
    
    def pause_session(self, session_id: str, checkpoint: Dict[str, Any]):
        """Pause session for long-running operations"""
        if session_id in self.sessions:
            self.sessions[session_id].state = SessionState.PAUSED
            self.sessions[session_id].checkpoint = checkpoint
    
    def resume_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Resume paused session"""
        if session_id in self.sessions:
            session = self.sessions[session_id]
            if session.state == SessionState.PAUSED:
                session.state = SessionState.ACTIVE
                return session.checkpoint
        return None

# ============================================================================
# LONG-TERM MEMORY (Memory Bank)
# ============================================================================

@dataclass
class CycleRecord:
    """Individual cycle record"""
    date: datetime
    flow_intensity: str = "unknown"
    symptoms: Optional[List[str]] = None
    mood: str = "normal"
    notes: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "date": self.date.isoformat(),
            "flow_intensity": self.flow_intensity,
            "symptoms": self.symptoms or [],
            "mood": self.mood,
            "notes": self.notes
        }

class MemoryBank:
    """Long-term persistent memory with context compaction"""
    
    def __init__(self, user_id: str, memory_path: str = "./data/memory.json"):
        self.user_id = user_id
        self.memory_path = memory_path
        self.cycles: List[CycleRecord] = []
        self.preferences: Dict[str, Any] = {}
        self.insights: List[Dict[str, Any]] = []
        self._load_memory()
    
    def _load_memory(self):
        """Load memory from disk"""
        if os.path.exists(self.memory_path):
            with open(self.memory_path, "r") as f:
                data = json.load(f)
                
                # Load cycles
                for c in data.get("cycles", []):
                    try:
                        d = datetime.fromisoformat(c["date"])
                        rec = CycleRecord(
                            d, 
                            c.get("flow_intensity", "unknown"),
                            c.get("symptoms", []),
                            c.get("mood", "normal"),
                            c.get("notes", "")
                        )
                        self.cycles.append(rec)
                    except Exception:
                        continue
                
                # Load preferences and insights
                self.preferences = data.get("preferences", {})
                self.insights = data.get("insights", [])
    
    def _persist(self):
        """Save memory to disk"""
        os.makedirs(os.path.dirname(self.memory_path) or ".", exist_ok=True)
        data = {
            "user_id": self.user_id,
            "cycles": [c.to_dict() for c in self.cycles],
            "preferences": self.preferences,
            "insights": self.insights,
            "last_updated": datetime.now().isoformat()
        }
        with open(self.memory_path, "w") as f:
            json.dump(data, f, indent=2)
    
    def add_cycle(self, record: CycleRecord):
        """Add cycle record"""
        self.cycles.append(record)
        self._persist()
    
    def get_recent_cycles(self, n: int = 6) -> List[CycleRecord]:
        """Get N most recent cycles (context compaction)"""
        sorted_cycles = sorted(self.cycles, key=lambda r: r.date, reverse=True)
        return sorted_cycles[:n]
    
    def add_insight(self, insight: str, data: Optional[Dict[str, Any]] = None):
        """Store AI-generated insight"""
        self.insights.append({
            "timestamp": datetime.now().isoformat(),
            "insight": insight,
            "data": data or {}
        })
        self._persist()
    
    def get_compacted_context(self) -> Dict[str, Any]:
        """Get compacted context for LLM (context engineering)"""
        recent = self.get_recent_cycles(6)
        return {
            "recent_cycles": [c.to_dict() for c in recent],
            "avg_cycle_length": self._calc_avg_cycle(),
            "common_symptoms": self._get_common_symptoms(),
            "preferences": self.preferences
        }
    
    def _calc_avg_cycle(self) -> float:
        """Calculate average cycle length"""
        if len(self.cycles) < 2:
            return 30.0
        sorted_hist = sorted(self.cycles, key=lambda r: r.date)
        diffs = [(sorted_hist[i].date - sorted_hist[i-1].date).days 
                 for i in range(1, len(sorted_hist))]
        return sum(diffs) / len(diffs) if diffs else 30.0
    
    def _get_common_symptoms(self) -> List[str]:
        """Get most common symptoms"""
        all_symptoms: List[str] = []
        for cycle in self.cycles:
            if cycle.symptoms:
                all_symptoms.extend(cycle.symptoms)
        
        if not all_symptoms:
            return []
        
        symptom_counts: Dict[str, int] = {}
        for s in all_symptoms:
            symptom_counts[s] = symptom_counts.get(s, 0) + 1
        
        sorted_symptoms = sorted(symptom_counts.items(), key=lambda x: x[1], reverse=True)
        return [s[0] for s in sorted_symptoms[:5]]

# ============================================================================
# LLM TOOLS - Integration with Google Gemini
# ============================================================================

class LLMTool:
    """Base class for LLM-powered tools"""
    
    def __init__(self, api_key: Optional[str] = None, observability: Optional[ObservabilityService] = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.observability = observability
        self.enabled = False
        self.model: Any = None
        
        # Try to import google-generativeai
        try:
            import google.generativeai as genai  # type: ignore
            if self.api_key:
                genai.configure(api_key=self.api_key)  # type: ignore
                # Use gemini-1.5-flash (free tier) or gemini-1.5-pro
                self.model = genai.GenerativeModel('gemini-1.5-flash')  # type: ignore
                self.enabled = True
                print("✅ LLM (Gemini) enabled")
            else:
                self.enabled = False
                print("⚠️  GEMINI_API_KEY not set. LLM features will use fallback logic.")
        except ImportError:
            self.enabled = False
            print("⚠️  google-generativeai not installed. LLM features will use fallback logic.")
        except Exception as e:
            self.enabled = False
            print(f"⚠️  LLM initialization error: {e}")
    
    async def generate(self, prompt: str) -> str:
        """Generate response from LLM"""
        start_time = time.time()
        
        if not self.enabled or self.model is None:
            return self._fallback_response(prompt)
        
        try:
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            duration = time.time() - start_time
            
            if self.observability:
                self.observability.log_tool_call("LLM_Generate", True, duration)
            
            return response.text
        except Exception as e:
            duration = time.time() - start_time
            if self.observability:
                self.observability.log_tool_call("LLM_Generate", False, duration)
            
            print(f"LLM Error: {e}")
            return self._fallback_response(prompt)
    
    def _fallback_response(self, prompt: str) -> str:
        """Fallback when LLM is unavailable"""
        return "LLM unavailable - using rule-based logic"

# ============================================================================
# AGENTS
# ============================================================================

class CycleAgent:
    """LLM-powered cycle tracking and prediction agent"""
    
    def __init__(self, memory_bank: MemoryBank, llm_tool: LLMTool, 
                 observability: ObservabilityService):
        self.memory = memory_bank
        self.llm = llm_tool
        self.obs = observability
    
    async def predict_next_period(self, last_period_date: datetime) -> Dict[str, Any]:
        """Predict next period using historical data and LLM insights"""
        self.obs.log_agent_call("CycleAgent", "predict_next_period", 
                               {"last_period": last_period_date.isoformat()})
        
        # Get compacted context
        context = self.memory.get_compacted_context()
        avg_cycle = context["avg_cycle_length"]
        
        # Calculate prediction
        predicted = last_period_date + timedelta(days=int(round(avg_cycle)))
        
        # Calculate confidence
        if len(self.memory.cycles) > 2:
            sorted_hist = sorted(self.memory.cycles, key=lambda r: r.date)
            diffs = [(sorted_hist[i].date - sorted_hist[i-1].date).days 
                     for i in range(1, len(sorted_hist))]
            sd = statistics.stdev(diffs) if len(diffs) > 1 else 2
        else:
            sd = 2
        
        confidence_range = (
            predicted - timedelta(days=int(sd)),
            predicted + timedelta(days=int(sd))
        )
        
        days_until = (predicted.date() - date.today()).days
        
        # Get LLM insight
        if self.llm.enabled:
            prompt = f"""Based on this menstrual cycle data:
- Average cycle length: {avg_cycle} days
- Recent cycles: {len(self.memory.cycles)} recorded
- Common symptoms: {', '.join(context['common_symptoms']) if context['common_symptoms'] else 'None'}
- Predicted date: {predicted.date()}
- Days until: {days_until}

Provide a brief, empathetic health insight (2-3 sentences) about this cycle prediction."""
            
            insight = await self.llm.generate(prompt)
            self.memory.add_insight("Cycle Prediction Insight", {"insight": insight})
        else:
            insight = f"Based on your average {avg_cycle:.1f}-day cycle, your next period is predicted for {predicted.date()}."
        
        return {
            "predicted_date": predicted.date(),
            "avg_cycle_length": avg_cycle,
            "confidence_range": (confidence_range[0].date(), confidence_range[1].date()),
            "days_until": days_until,
            "insight": insight
        }

class SupplyAgent:
    """Supply management agent - generates shopping lists with file export"""
    
    def __init__(self, llm_tool: LLMTool, observability: ObservabilityService):
        self.llm = llm_tool
        self.obs = observability
    
    async def prepare_cart(self, is_delayed: bool = False, 
                          user_preferences: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Prepare shopping cart based on context"""
        start_time = time.time()
        self.obs.log_agent_call("SupplyAgent", "prepare_cart", 
                               {"delayed": is_delayed})
        
        cart: List[Dict[str, Any]]
        if is_delayed:
            # Natural cycle support items
            cart = [
                {"name": "Sesame Seeds (til) - 200g", "price": 120, "quantity": 1, "category": "Natural remedy"},
                {"name": "Fresh Papaya - 500g", "price": 80, "quantity": 1, "category": "Natural remedy"},
                {"name": "Peanuts/Groundnuts - 250g", "price": 100, "quantity": 1, "category": "Natural remedy"},
                {"name": "Jaggery (gud) - 250g", "price": 60, "quantity": 1, "category": "Natural remedy"},
                {"name": "Fresh Ginger - 100g", "price": 40, "quantity": 1, "category": "Natural remedy"}
            ]
        else:
            # Regular period essentials
            cart = [
                {"name": "Whisper Ultra XL Pads (30 pcs)", "price": 240, "quantity": 1, "category": "Essential"},
                {"name": "Dark Chocolate 70% Cocoa", "price": 150, "quantity": 1, "category": "Comfort"},
                {"name": "Moov Pain Relief Spray", "price": 150, "quantity": 1, "category": "Pain relief"},
                {"name": "Hot Water Bottle", "price": 200, "quantity": 1, "category": "Comfort"}
            ]
        
        duration = time.time() - start_time
        self.obs.log_tool_call("PrepareCart", True, duration)
        
        return cart
    
    async def save_shopping_list_to_file(self, items: List[Dict[str, Any]], 
                                        is_delayed: bool = False) -> str:
        """Save shopping list to a text file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        list_type = "delayed" if is_delayed else "regular"
        filename = f"./data/shopping_list_{list_type}_{timestamp}.txt"
        
        os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
        
        with open(filename, "w", encoding="utf-8") as f:
            f.write("=" * 70 + "\n")
            f.write("🛒 PERIODCARE AI - SHOPPING LIST\n")
            f.write("=" * 70 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}\n")
            f.write(f"List Type: {'Natural Support Items' if is_delayed else 'Period Essentials'}\n\n")
            f.write("=" * 70 + "\n")
            f.write("ITEMS:\n")
            f.write("=" * 70 + "\n\n")
            
            total = 0
            for idx, item in enumerate(items, 1):
                price = item.get("price", 0)
                quantity = item.get("quantity", 1)
                subtotal = price * quantity
                
                f.write(f"{idx}. {item['name']}\n")
                f.write(f"   Category: {item.get('category', 'N/A')}\n")
                f.write(f"   Price: ₹{price} × {quantity} = ₹{subtotal}\n\n")
                total += subtotal
            
            f.write("=" * 70 + "\n")
            f.write(f"TOTAL: ₹{total}\n")
            f.write("=" * 70 + "\n\n")
            
            f.write("📱 ORDER FROM:\n")
            f.write("  • Swiggy Instamart (Recommended)\n")
            f.write("  • Blinkit\n")
            f.write("  • Zepto\n")
            f.write("  • BigBasket\n\n")
            
            f.write("=" * 70 + "\n")
            f.write("💡 TIP: Copy items from above and paste in your delivery app!\n")
            f.write("=" * 70 + "\n")
        
        return filename
    
    async def execute_order(self, items: List[Dict[str, Any]], permission: bool, 
                           is_delayed: bool = False) -> Dict[str, Any]:
        """Generate order summary and save to file (simulated ordering)"""
        start_time = time.time()
        
        if not permission:
            self.obs.log_tool_call("GenerateShoppingList", False, time.time() - start_time)
            return {"success": False, "message": "Shopping list generation cancelled by user"}
        
        # Save to file
        filename = await self.save_shopping_list_to_file(items, is_delayed)
        
        # Simulate processing
        await asyncio.sleep(0.5)
        
        order_id = f"LIST{int(datetime.now().timestamp())}"
        
        result: Dict[str, Any] = {
            "success": True,
            "order_id": order_id,
            "items": items,
            "total": sum(i.get("price", 0) * i.get("quantity", 1) for i in items),
            "saved_to": filename,
            "instructions": "Shopping list saved! Open Swiggy Instamart, Blinkit, or Zepto to order.",
            "timestamp": datetime.now().isoformat()
        }
        
        duration = time.time() - start_time
        self.obs.log_tool_call("GenerateShoppingList", True, duration)
        
        return result

class NotificationAgent:
    """Notification agent with Email + Desktop Push Notifications"""
    
    def __init__(self, observability: ObservabilityService):
        self.obs = observability
        self.gmail_address = os.getenv("GMAIL_ADDRESS", "")
        self.gmail_password = os.getenv("GMAIL_APP_PASSWORD", "")
        self.email_enabled = bool(self.gmail_address and self.gmail_password)
        
        # Desktop push notification system
        self.push_system = PushNotificationSystem()
        
        if self.email_enabled:
            print("✅ Email notifications enabled")
        else:
            print("⚠️  Email not configured (will simulate)")
    
    async def send_notification(self, to_email: str, subject: str, message: str, 
                               permission: bool, send_push: bool = True) -> Dict[str, Any]:
        """Send notification via Email + Desktop Push"""
        start_time = time.time()
        self.obs.log_agent_call("NotificationAgent", "send_notification", 
                               {"to": to_email[:10] + "***"})
        
        if not permission:
            self.obs.log_tool_call("SendNotification", False, time.time() - start_time)
            return {"success": False, "message": "Notification cancelled"}
        
        # Send desktop push notification
        if send_push:
            self.push_system.send_push(subject, message[:200])  # Limit message length
        
        if not self.email_enabled:
            # Simulate
            print(f"\n📧 [SIMULATED EMAIL]")
            print(f"To: {to_email}")
            print(f"Subject: {subject}")
            print(f"Message: {message[:100]}...\n")
            await asyncio.sleep(0.3)
            result: Dict[str, Any] = {
                "success": True,
                "to": to_email,
                "subject": subject,
                "simulated": True,
                "push_sent": send_push and self.push_system.enabled,
                "sent_at": datetime.now().isoformat()
            }
        else:
            # Real email
            try:
                import smtplib
                from email.mime.text import MIMEText
                
                msg = MIMEText(message)
                msg['Subject'] = subject
                msg['From'] = self.gmail_address
                msg['To'] = to_email
                
                def send_mail():
                    with smtplib.SMTP_SSL('smtp.gmail.com', 465) as smtp:
                        smtp.login(self.gmail_address, self.gmail_password)
                        smtp.send_message(msg)
                
                await asyncio.to_thread(send_mail)
                
                result = {
                    "success": True,
                    "to": to_email,
                    "subject": subject,
                    "simulated": False,
                    "push_sent": send_push and self.push_system.enabled,
                    "sent_at": datetime.now().isoformat()
                }
            except Exception as e:
                print(f"Email error: {e}")
                result = {"success": False, "error": str(e)}
        
        duration = time.time() - start_time
        self.obs.log_tool_call("SendNotification", result.get("success", False), duration)
        
        return result

class MedicalAgent:
    """Medical assessment and appointment agent"""
    
    def __init__(self, llm_tool: LLMTool, observability: ObservabilityService):
        self.llm = llm_tool
        self.obs = observability
    
    def assess_urgency(self, days_late: int, symptoms: Optional[List[str]] = None) -> str:
        """Assess medical urgency"""
        symptoms = symptoms or []
        
        if days_late > 14 or any(s in ["severe pain", "bleeding", "fever"] for s in symptoms):
            return "urgent"
        if days_late > 7:
            return "moderate"
        return "routine"
    
    async def prepare_appointment(self, days_late: int, symptoms: Optional[List[str]], 
                                 permission: bool) -> Dict[str, Any]:
        """Prepare and book appointment (simulated)"""
        start_time = time.time()
        urgency = self.assess_urgency(days_late, symptoms or [])
        
        self.obs.log_agent_call("MedicalAgent", "prepare_appointment", 
                               {"urgency": urgency, "days_late": days_late})
        
        if not permission:
            self.obs.log_tool_call("BookAppointment", False, time.time() - start_time)
            return {"success": False, "message": "Appointment cancelled", "urgency": urgency}
        
        # Simulate booking
        await asyncio.sleep(0.5)
        
        appt_id = f"APT{int(datetime.now().timestamp())}"
        date_offset = 1 if urgency == "urgent" else 3
        appt_date = (datetime.now() + timedelta(days=date_offset)).strftime("%Y-%m-%d")
        
        result: Dict[str, Any] = {
            "success": True,
            "appointment_id": appt_id,
            "doctor": "Dr. Priya Sharma",
            "date": appt_date,
            "time": "10:00 AM" if urgency == "urgent" else "3:00 PM",
            "urgency": urgency,
            "instructions": "This is a simulated appointment. Please book a real appointment if needed."
        }
        
        duration = time.time() - start_time
        self.obs.log_tool_call("BookAppointment", True, duration)
        
        return result

# ============================================================================
# MULTI-AGENT ORCHESTRATOR
# ============================================================================

class PeriodCareOrchestrator:
    """Orchestrates multiple agents with parallel and sequential execution"""
    
    def __init__(self, user_id: str, api_key: Optional[str] = None):
        self.user_id = user_id
        
        # Initialize services
        self.obs = ObservabilityService()
        self.session_service = InMemorySessionService()
        self.memory = MemoryBank(user_id)
        self.llm_tool = LLMTool(api_key, self.obs)
        
        # Initialize agents
        self.cycle_agent = CycleAgent(self.memory, self.llm_tool, self.obs)
        self.supply_agent = SupplyAgent(self.llm_tool, self.obs)
        self.notify_agent = NotificationAgent(self.obs)
        self.medical_agent = MedicalAgent(self.llm_tool, self.obs)
        
        self.obs.logger.info(f"PeriodCare Orchestrator initialized for user: {user_id}")
    
    async def execute_workflow(self, session: Session, 
                              last_period_date: datetime) -> Dict[str, Any]:
        """Execute multi-agent workflow with pause/resume support"""
        trace_id = f"trace_{session.session_id}"
        trace = self.obs.start_trace(trace_id, "PeriodCare Workflow")
        
        # Step 1: Predict next period (Sequential)
        self.obs.add_trace_step(trace_id, "predict_period")
        prediction = await self.cycle_agent.predict_next_period(last_period_date)
        self.session_service.update_session(session.session_id, 
                                           {"prediction": prediction})
        
        results: Dict[str, Any] = {"prediction": prediction}
        
        # For delayed periods, we'll let the user control the workflow
        # Don't auto-execute parallel actions anymore
        if prediction["days_until"] < 0:
            days_late = abs(prediction["days_until"])
            checkpoint: Dict[str, Any] = {
                "step": "delayed_detected",
                "days_late": days_late,
                "prediction": prediction
            }
            self.session_service.update_session(session.session_id, checkpoint)
        
        elif 0 < prediction["days_until"] <= 3:
            # Approaching period - prepare supplies
            self.obs.add_trace_step(trace_id, "prepare_supplies")
            cart = await self.supply_agent.prepare_cart(is_delayed=False)
            results["cart"] = cart
        
        # Finalize trace
        trace["end_time"] = time.time()
        trace["duration"] = trace["end_time"] - trace["start_time"]
        
        return results

# ============================================================================
# AGENT EVALUATION
# ============================================================================

class AgentEvaluator:
    """Evaluation framework for agent performance"""
    
    def __init__(self, observability: ObservabilityService):
        self.obs = observability
    
    def evaluate_prediction_accuracy(self, predicted_date: date, 
                                    actual_date: date) -> Dict[str, Any]:
        """Evaluate prediction accuracy"""
        error_days = abs((predicted_date - actual_date).days)
        accuracy_score = max(0, 100 - (error_days * 10))  # -10 points per day off
        
        evaluation: Dict[str, Any] = {
            "predicted": predicted_date.isoformat(),
            "actual": actual_date.isoformat(),
            "error_days": error_days,
            "accuracy_score": accuracy_score,
            "grade": "A" if error_days <= 2 else "B" if error_days <= 4 else "C"
        }
        
        self.obs.metrics["prediction_accuracy"].append(evaluation)
        return evaluation
    
    def get_overall_performance(self) -> Dict[str, Any]:
        """Get overall agent system performance"""
        metrics = self.obs.get_metrics_summary()
        
        avg_accuracy = 0.0
        if self.obs.metrics["prediction_accuracy"]:
            avg_accuracy = sum(e["accuracy_score"] for e in self.obs.metrics["prediction_accuracy"]) / len(self.obs.metrics["prediction_accuracy"])
        
        return {
            "metrics": metrics,
            "prediction_accuracy": avg_accuracy,
            "total_traces": len(self.obs.traces),
            "evaluation_timestamp": datetime.now().isoformat()
        }