# periodcare_main.py
"""
PeriodCare AI - Main Interactive Application
WITH: Desktop Push Notifications + Email + Simulated Ordering + Shopping List Files
"""

import asyncio
import sys
import os
from datetime import datetime
from typing import Optional
from periodcare_agents import (
    PeriodCareOrchestrator,
    CycleRecord,
    AgentEvaluator,
    SessionState
)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def print_banner():
    """Print application banner"""
    print("\n" + "="*70)
    print("                    🩸 PERIODCARE AI 🩸")
    print("        Multi-Agent Period Tracking & Health Assistant")
    print("           WITH: Push Notifications + Smart Lists")
    print("="*70 + "\n")

def print_section(title: str):
    """Print section header"""
    print(f"\n{'─'*70}")
    print(f"  {title}")
    print(f"{'─'*70}")

def print_subsection(title: str):
    """Print subsection"""
    print(f"\n{'─'*70}")
    print(f"{title}")
    print(f"{'─'*70}")

def get_user_input(prompt: str, default: Optional[str] = None) -> str:
    """Get user input with optional default"""
    try:
        full_prompt = f"{prompt}"
        if default:
            full_prompt += f" [{default}]"
        full_prompt += ": "
        
        response = input(full_prompt).strip()
        return response if response else (default or "")
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user.")
        sys.exit(0)
    except EOFError:
        return default or ""

def get_yes_no(prompt: str, default: bool = True) -> bool:
    """Get yes/no input from user"""
    default_text = "yes" if default else "no"
    response = get_user_input(f"{prompt} (yes/no)", default_text).lower()
    return response in ["yes", "y", "true", "1"]

def display_shopping_list(items: list, is_delayed: bool = False):
    """Display formatted shopping list"""
    list_type = "Natural Support Items" if is_delayed else "Period Essentials"
    
    print(f"\n🛒 {list_type}:")
    print("─" * 70)
    
    total = 0
    for idx, item in enumerate(items, 1):
        price = item.get('price', 0)
        quantity = item.get('quantity', 1)
        subtotal = price * quantity
        
        category = item.get('category', '')
        category_emoji = {
            'Essential': '⭐',
            'Natural remedy': '🌿',
            'Comfort': '💝',
            'Pain relief': '💊'
        }.get(category, '📦')
        
        print(f"{idx}. {category_emoji} {item['name']}")
        print(f"   ₹{price} × {quantity} = ₹{subtotal}")
        total += subtotal
    
    print("─" * 70)
    print(f"💰 TOTAL: ₹{total}")
    print("\n📱 Order from: Swiggy Instamart | Blinkit | Zepto | BigBasket")

# ============================================================================
# MAIN APPLICATION
# ============================================================================

async def main():
    """Main application entry point"""
    
    print_banner()
    
    # Configuration
    print("📋 Configuration")
    print("─" * 70)
    
    user_id = get_user_input("Enter user ID", "mona")
    
    # Check if API key is in environment or hardcoded
    api_key = os.getenv("GEMINI_API_KEY", "")
    
    if not api_key:
        api_key = get_user_input("Enter Gemini API key (optional, press Enter to skip)", "")
    
    if not api_key:
        print("\n⚠️  No API key provided. LLM features will use fallback logic.")
        print("   To enable LLM: Set GEMINI_API_KEY in .env file")
        print("   Get key at: https://makersuite.google.com/app/apikey\n")
    else:
        print(f"\n✅ API key detected: {api_key[:10]}...\n")
    
    # Initialize orchestrator
    print("🚀 Initializing PeriodCare AI...")
    orchestrator = PeriodCareOrchestrator(user_id, api_key if api_key else None)
    evaluator = AgentEvaluator(orchestrator.obs)
    
    # Create session
    session = orchestrator.session_service.create_session(user_id)
    print(f"✅ Session created: {session.session_id}")
    
    # Seed data if needed
    if not orchestrator.memory.cycles:
        print("\n📊 No cycle history found. Seeding with sample data...")
        orchestrator.memory.add_cycle(CycleRecord(
            date=datetime(2025, 9, 3),
            flow_intensity="medium",
            symptoms=["cramps", "fatigue"],
            mood="neutral"
        ))
        orchestrator.memory.add_cycle(CycleRecord(
            date=datetime(2025, 10, 8),
            flow_intensity="heavy",
            symptoms=["cramps", "headache"],
            mood="irritable"
        ))
        print("✅ Sample data loaded: Sept 3, 2025 & Oct 8, 2025")
    
    # Main workflow
    print_section("🔮 PERIOD PREDICTION & WORKFLOW")
    
    # Get last period date
    last_cycle = orchestrator.memory.cycles[-1]
    print(f"\nLast recorded period: {last_cycle.date.strftime('%B %d, %Y')}")
    
    use_last = get_yes_no("Use this date for prediction?", True)
    
    if use_last:
        last_period_date = last_cycle.date
    else:
        date_str = get_user_input("Enter last period date (YYYY-MM-DD)", 
                                 last_cycle.date.strftime("%Y-%m-%d"))
        try:
            last_period_date = datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            print("⚠️  Invalid date format. Using last recorded date.")
            last_period_date = last_cycle.date
    
    # Execute multi-agent workflow
    print("\n⚙️  Executing multi-agent workflow...")
    print("   → Sequential: Cycle prediction")
    print("   → User-controlled: Actions based on prediction")
    
    results = await orchestrator.execute_workflow(session, last_period_date)
    
    # Display prediction results
    print_section("📊 PREDICTION RESULTS")
    
    prediction = results["prediction"]
    print(f"\n🗓️  Predicted next period: {prediction['predicted_date']}")
    print(f"📏 Average cycle length: {prediction['avg_cycle_length']:.1f} days")
    print(f"📍 Confidence range: {prediction['confidence_range'][0]} to {prediction['confidence_range'][1]}")
    
    days_until = prediction['days_until']
    if days_until < 0:
        print(f"\n⚠️  DELAY DETECTED: {abs(days_until)} days late")
    elif days_until == 0:
        print(f"\n📅 Your period is predicted for TODAY")
    else:
        print(f"\n⏰ Days until predicted period: {days_until}")
    
    # Display LLM insight if available
    if "insight" in prediction and prediction["insight"] != "LLM unavailable - using rule-based logic":
        print(f"\n💡 AI Insight:")
        print(f"   {prediction['insight']}")
    
    # Handle delayed period scenario
    if days_until < 0:
        print_section("🚨 DELAYED PERIOD - RECOMMENDED ACTIONS")
        
        days_late = abs(days_until)
        print(f"\n⚠️  Your period is {days_late} days late.")
        print("Let me help you with the next steps.\n")
        
        # Step 1: Natural support items cart
        print_subsection("STEP 1: Natural Support Items")
        
        cart = await orchestrator.supply_agent.prepare_cart(is_delayed=True)
        display_shopping_list(cart, is_delayed=True)
        
        # Ask permission to generate shopping list
        if get_yes_no("\n   💾 Would you like me to save this as a shopping list file?", True):
            order_result = await orchestrator.supply_agent.execute_order(
                cart, 
                permission=True,
                is_delayed=True
            )
            if order_result["success"]:
                print(f"\n   ✅ Shopping list saved!")
                print(f"   📄 File: {order_result['saved_to']}")
                print(f"   🆔 List ID: {order_result['order_id']}")
                print(f"\n   📋 Open the file and copy items to your delivery app!")
        else:
            print("   ⏭️  Skipped shopping list generation.")
        
        # Step 2: Notify family
        print_subsection("STEP 2: Family Notification")
        
        mom_email = os.getenv("MOM_EMAIL", "mom@example.com")
        print(f"\n   Notification will be sent to: {mom_email}")
        
        if get_yes_no("   📧 Should I notify your mom about the delay?", True):
            message = f"""Hi Mom! 👋

Just wanted to keep you updated:

• My period is {days_late} days late
• I'm monitoring the situation  
• I'll consult a doctor if needed
• No need to worry, just keeping you informed

Love you! ❤️

---
Sent automatically by PeriodCare AI"""
            
            notif = await orchestrator.notify_agent.send_notification(
                mom_email,
                f"Period Update - {days_late} Days Delay",
                message,
                permission=True,
                send_push=True
            )
            if notif["success"]:
                if notif.get("simulated"):
                    print(f"   ✅ Email notification simulated")
                else:
                    print(f"   ✅ Email sent to {mom_email}")
                
                if notif.get("push_sent"):
                    print(f"   🔔 Desktop push notification sent")
                
                print(f"   📧 Sent at: {notif['sent_at']}")
        else:
            print("   ⏭️  Skipped family notification.")
        
        # Step 3: Medical appointment (if >7 days)
        if days_late > 7:
            print_subsection("STEP 3: Medical Consultation")
            print(f"\n   ⚕️  Since your period is {days_late} days late, I recommend consulting a doctor.")
            
            if get_yes_no("   🏥 Should I prepare an appointment summary?", True):
                appt = await orchestrator.medical_agent.prepare_appointment(days_late, [], permission=True)
                if appt["success"]:
                    print(f"\n   ✅ Appointment details prepared:")
                    print(f"   👩‍⚕️  Doctor: {appt['doctor']}")
                    print(f"   📅 Suggested Date: {appt['date']} at {appt['time']}")
                    print(f"   🚨 Urgency: {appt['urgency'].upper()}")
                    print(f"   🆔 Reference ID: {appt['appointment_id']}")
                    print(f"\n   ℹ️  {appt['instructions']}")
            else:
                print("   ⏭️  Skipped appointment preparation.")
        
        # Step 4: LLM Recommendations
        if orchestrator.llm_tool.enabled:
            print_subsection("STEP 4: Personalized Health Recommendations")
            
            remedy_prompt = f"""A woman's period is {days_late} days late. Her average cycle is {prediction['avg_cycle_length']} days. 

Provide 5 simple, safe home remedies she can try to help regulate her cycle. Format as a numbered list.
Keep it brief, practical, and evidence-based. Include dietary and lifestyle suggestions."""
            
            print("\n   🔄 Consulting AI for personalized recommendations...")
            remedies = await orchestrator.llm_tool.generate(remedy_prompt)
            print(f"\n   💡 AI Recommendations:\n")
            for line in remedies.split('\n'):
                if line.strip():
                    print(f"      {line}")
        else:
            print_subsection("STEP 4: General Recommendations")
            print("\n   💡 General Tips:")
            print("      1. Stay hydrated - drink 8-10 glasses of water daily")
            print("      2. Reduce stress - try meditation or yoga")
            print("      3. Maintain regular sleep schedule")
            print("      4. Eat balanced meals with whole foods")
            print("      5. Light exercise like walking can help")
        
        print("\n" + "─" * 70)
    
    # Handle approaching period
    elif 0 < days_until <= 3:
        print_section("📦 PERIOD APPROACHING - SUPPLIES")
        
        if "cart" in results and results["cart"]:
            display_shopping_list(results["cart"], is_delayed=False)
            
            if get_yes_no("\n   💾 Would you like me to save this as a shopping list file?", True):
                order_result = await orchestrator.supply_agent.execute_order(
                    results["cart"],
                    permission=True,
                    is_delayed=False
                )
                if order_result["success"]:
                    print(f"\n   ✅ Shopping list saved!")
                    print(f"   📄 File: {order_result['saved_to']}")
                    print(f"   🆔 List ID: {order_result['order_id']}")
                    
                    # Send push notification
                    orchestrator.notify_agent.push_system.send_push(
                        "Period Approaching! 🩸",
                        f"Your period is expected in {days_until} days. Shopping list ready!"
                    )
    
    # Record actual period if applicable
    if days_until <= 0:
        print_section("📝 PERIOD CONFIRMATION")
        
        got_period = get_yes_no(
            f"Did your period start on or after {prediction['predicted_date']}?",
            False
        )
        
        if got_period:
            # Record new cycle
            actual_date_str = get_user_input(
                "Enter actual start date (YYYY-MM-DD)",
                datetime.now().strftime("%Y-%m-%d")
            )
            try:
                actual_date = datetime.strptime(actual_date_str, "%Y-%m-%d")
                
                # Get additional info
                flow = get_user_input("Flow intensity (light/medium/heavy)", "medium")
                symptoms_str = get_user_input("Symptoms (comma-separated)", "")
                symptoms = [s.strip() for s in symptoms_str.split(",")] if symptoms_str else []
                mood = get_user_input("Mood (happy/neutral/irritable/sad)", "neutral")
                
                new_cycle = CycleRecord(
                    date=actual_date,
                    flow_intensity=flow,
                    symptoms=symptoms,
                    mood=mood
                )
                
                orchestrator.memory.add_cycle(new_cycle)
                print(f"\n✅ Cycle recorded for {actual_date.strftime('%B %d, %Y')}")
                
                # Send push notification
                orchestrator.notify_agent.push_system.send_push(
                    "Period Recorded ✅",
                    f"Cycle data saved for {actual_date.strftime('%B %d')}"
                )
                
                # Evaluate prediction accuracy
                evaluation = evaluator.evaluate_prediction_accuracy(
                    prediction['predicted_date'],
                    actual_date.date()
                )
                
                print(f"\n📈 Prediction Accuracy:")
                print(f"   Error: {evaluation['error_days']} days")
                print(f"   Score: {evaluation['accuracy_score']}/100")
                print(f"   Grade: {evaluation['grade']}")
                
            except ValueError:
                print("⚠️  Invalid date format. Cycle not recorded.")
    
    # Show observability metrics
    print_section("📊 SYSTEM PERFORMANCE METRICS")
    
    metrics = evaluator.get_overall_performance()
    
    print(f"\n🤖 Agent Activity:")
    for agent, count in metrics['metrics']['agent_breakdown'].items():
        print(f"   • {agent}: {count} calls")
    
    print(f"\n🔧 Tool Performance:")
    for tool, stats in metrics['metrics']['tool_performance'].items():
        print(f"   • {tool}:")
        print(f"     Success Rate: {stats['success_rate']:.1f}%")
        print(f"     Avg Duration: {stats['avg_duration']:.3f}s")
    
    if metrics['prediction_accuracy'] > 0:
        print(f"\n🎯 Prediction Accuracy: {metrics['prediction_accuracy']:.1f}/100")
    
    print(f"\n📋 Total Traces: {metrics['total_traces']}")
    
    # Session summary
    print_section("💾 SESSION SUMMARY")
    
    print(f"\n Session ID: {session.session_id}")
    print(f" User ID: {session.user_id}")
    print(f" Status: {session.state.value}")
    print(f" Created: {session.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" Duration: {(session.updated_at - session.created_at).seconds}s")
    
    print(f"\n💾 Memory saved to: {orchestrator.memory.memory_path}")
    print(f"📊 Logs saved to: ./logs/periodcare.log")
    print(f"🛒 Shopping lists saved to: ./data/shopping_list_*.txt")
    
    # Final message
    print("\n" + "="*70)
    print("                   Thank you for using PeriodCare AI!")
    print("                     Stay healthy and informed 💕")
    print("="*70 + "\n")

# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    print("🚀 Starting PeriodCare AI - Multi-Agent System\n")
    
    try:
        # Run async main
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        asyncio.run(main())
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Application interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)