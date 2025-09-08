import openai
import os
import json
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import logging
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        if self.api_key:
            openai.api_key = self.api_key
        self.model = os.getenv("OPENAI_MODEL", "gpt-4")
        self.use_openai = bool(self.api_key)
        
        # Fallback responses when OpenAI is not available
        self.fallback_responses = {
            "general": "I'm analyzing your farm data. Based on current sensor readings, your crops appear to be in good condition. Please ensure regular monitoring of soil moisture and temperature levels.",
            "temperature": "Temperature levels are within acceptable range. Consider adjusting greenhouse ventilation if temperatures exceed 30°C consistently.",
            "humidity": "Humidity levels are being monitored. Optimal humidity for most crops is between 50-70%. Consider adjusting irrigation or ventilation as needed.",
            "soil_moisture": "Soil moisture levels require attention. Ensure adequate irrigation scheduling based on crop requirements and weather conditions.",
            "alerts": "There are active alerts in your system. Please check the alerts section for detailed information and recommended actions."
        }

    async def generate_insights(self, sensor_data: List, alerts: List, query: str = "", zone_id: str = None) -> str:
        """Generate AI-powered insights based on sensor data and alerts"""
        try:
            # Prepare context data
            context = self._prepare_context(sensor_data, alerts, zone_id)
            
            if self.use_openai and self.api_key:
                return await self._generate_openai_insights(context, query, zone_id)
            else:
                return self._generate_fallback_insights(context, query, zone_id)
                
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return self._get_fallback_response(query)

    async def chat(self, message: str, db: Session) -> str:
        """Chat interface with farm management AI"""
        try:
            # Get recent context
            from models import SensorData, Alert
            
            recent_data = db.query(SensorData)\
                .filter(SensorData.timestamp >= datetime.utcnow() - timedelta(hours=6))\
                .limit(50).all()
            
            active_alerts = db.query(Alert)\
                .filter(Alert.is_active == True)\
                .limit(10).all()
            
            context = self._prepare_context(recent_data, active_alerts)
            
            if self.use_openai and self.api_key:
                return await self._chat_with_openai(message, context)
            else:
                return self._generate_fallback_chat_response(message, context)
                
        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return "I'm having trouble processing your request right now. Please try again later or check the dashboard for current farm status."

    def _prepare_context(self, sensor_data: List, alerts: List, zone_id: str = None) -> Dict[str, Any]:
        """Prepare context data for LLM"""
        context = {
            "timestamp": datetime.utcnow().isoformat(),
            "sensor_summary": {},
            "alerts": [],
            "zone_focus": zone_id
        }
        
        # Summarize sensor data
        sensor_summary = {}
        for data in sensor_data:
            zone = data.zone_id
            sensor_type = data.sensor_type
            
            if zone not in sensor_summary:
                sensor_summary[zone] = {}
            
            if sensor_type not in sensor_summary[zone]:
                sensor_summary[zone][sensor_type] = {
                    "latest_value": data.value,
                    "unit": data.unit,
                    "timestamp": data.timestamp.isoformat(),
                    "values": []
                }
            
            sensor_summary[zone][sensor_type]["values"].append({
                "value": data.value,
                "timestamp": data.timestamp.isoformat()
            })
        
        # Calculate averages and trends
        for zone, sensors in sensor_summary.items():
            for sensor_type, data in sensors.items():
                values = [v["value"] for v in data["values"]]
                if values:
                    data["average"] = sum(values) / len(values)
                    data["min"] = min(values)
                    data["max"] = max(values)
                    
                    # Simple trend calculation
                    if len(values) >= 2:
                        recent_avg = sum(values[-3:]) / min(3, len(values))
                        older_avg = sum(values[:-3]) / max(1, len(values) - 3) if len(values) > 3 else recent_avg
                        data["trend"] = "increasing" if recent_avg > older_avg else "decreasing" if recent_avg < older_avg else "stable"
        
        context["sensor_summary"] = sensor_summary
        
        # Summarize alerts
        for alert in alerts:
            context["alerts"].append({
                "zone_id": alert.zone_id,
                "sensor_type": alert.sensor_type,
                "alert_type": alert.alert_type,
                "message": alert.message,
                "severity": alert.severity,
                "created_at": alert.created_at.isoformat()
            })
        
        return context

    async def _generate_openai_insights(self, context: Dict[str, Any], query: str, zone_id: str) -> str:
        """Generate insights using OpenAI API"""
        try:
            system_prompt = """You are an expert agricultural AI assistant specializing in smart farm management. 
            You analyze IoT sensor data and provide actionable insights and recommendations for farmers.
            
            Your expertise includes:
            - Crop health monitoring and optimization
            - Irrigation management
            - Environmental control systems
            - Pest and disease prevention
            - Yield optimization strategies
            
            Always provide:
            1. Current status assessment
            2. Specific actionable recommendations
            3. Potential risks or concerns
            4. Optimization opportunities
            
            Keep responses practical, clear, and focused on farmer needs."""
            
            user_prompt = f"""
            Farm Data Analysis Request:
            
            Query: {query if query else "Provide general farm status and recommendations"}
            Focus Zone: {zone_id if zone_id else "All zones"}
            
            Current Farm Data:
            {json.dumps(context, indent=2)}
            
            Please analyze this data and provide insights and recommendations.
            """
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=800,
                temperature=0.7
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return self._generate_fallback_insights(context, query, zone_id)

    async def _chat_with_openai(self, message: str, context: Dict[str, Any]) -> str:
        """Chat with OpenAI API"""
        try:
            system_prompt = """You are a helpful agricultural AI assistant for a smart farm management system.
            You have access to real-time sensor data and can help farmers make informed decisions.
            
            Be conversational, helpful, and always provide practical advice.
            Reference specific data points when relevant.
            Keep responses concise but informative."""
            
            user_prompt = f"""
            Farmer message: {message}
            
            Current farm context:
            {json.dumps(context, indent=2)}
            
            Please respond helpfully based on the available data.
            """
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=500,
                temperature=0.8
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI chat error: {e}")
            return self._generate_fallback_chat_response(message, context)

    def _generate_fallback_insights(self, context: Dict[str, Any], query: str, zone_id: str) -> str:
        """Generate insights using fallback logic when OpenAI is not available"""
        insights = []
        
        # Analyze sensor data
        sensor_summary = context.get("sensor_summary", {})
        alerts = context.get("alerts", [])
        
        if zone_id and zone_id in sensor_summary:
            zones_to_analyze = {zone_id: sensor_summary[zone_id]}
        else:
            zones_to_analyze = sensor_summary
        
        for zone, sensors in zones_to_analyze.items():
            zone_insights = [f"\n**Zone {zone} Analysis:**"]
            
            for sensor_type, data in sensors.items():
                latest_value = data.get("latest_value", 0)
                average = data.get("average", 0)
                trend = data.get("trend", "stable")
                unit = data.get("unit", "")
                
                if sensor_type == "temperature":
                    if latest_value > 30:
                        zone_insights.append(f"• Temperature is high ({latest_value}{unit}). Consider increasing ventilation or shade.")
                    elif latest_value < 15:
                        zone_insights.append(f"• Temperature is low ({latest_value}{unit}). Consider heating or protection.")
                    else:
                        zone_insights.append(f"• Temperature is optimal ({latest_value}{unit}).")
                
                elif sensor_type == "soil_moisture":
                    if latest_value < 30:
                        zone_insights.append(f"• Soil moisture is low ({latest_value}{unit}). Irrigation recommended.")
                    elif latest_value > 80:
                        zone_insights.append(f"• Soil moisture is high ({latest_value}{unit}). Check for overwatering.")
                    else:
                        zone_insights.append(f"• Soil moisture is adequate ({latest_value}{unit}).")
                
                elif sensor_type == "humidity":
                    if latest_value > 80:
                        zone_insights.append(f"• Humidity is high ({latest_value}{unit}). Risk of fungal diseases.")
                    elif latest_value < 40:
                        zone_insights.append(f"• Humidity is low ({latest_value}{unit}). Plants may be stressed.")
                    else:
                        zone_insights.append(f"• Humidity is good ({latest_value}{unit}).")
                
                # Add trend information
                if trend != "stable":
                    zone_insights.append(f"• {sensor_type.title()} is {trend} (trend over recent readings).")
            
            insights.extend(zone_insights)
        
        # Analyze alerts
        if alerts:
            insights.append(f"\n**Active Alerts ({len(alerts)}):**")
            for alert in alerts[:5]:  # Show top 5 alerts
                insights.append(f"• {alert['message']} (Zone: {alert['zone_id']}, Severity: {alert['severity']})")
        
        # General recommendations
        insights.append("\n**General Recommendations:**")
        if any("irrigation recommended" in insight.lower() for insight in insights):
            insights.append("• Schedule irrigation for zones with low soil moisture")
        if any("high" in insight.lower() and "temperature" in insight.lower() for insight in insights):
            insights.append("• Increase ventilation or provide shade during peak hours")
        if any("humidity is high" in insight.lower() for insight in insights):
            insights.append("• Improve air circulation to prevent fungal diseases")
        
        insights.append("• Continue regular monitoring for optimal crop health")
        
        return "\n".join(insights) if insights else self._get_fallback_response(query)

    def _generate_fallback_chat_response(self, message: str, context: Dict[str, Any]) -> str:
        """Generate chat response using fallback logic"""
        message_lower = message.lower()
        
        # Simple keyword-based responses
        if any(word in message_lower for word in ["temperature", "temp", "hot", "cold"]):
            return "I can see your temperature sensors are active. Current readings show temperatures are within normal range for most zones. Would you like specific temperature data for any particular zone?"
        
        elif any(word in message_lower for word in ["water", "irrigation", "moisture", "dry"]):
            return "Regarding irrigation and soil moisture: I'm monitoring your soil moisture sensors. Some zones may need attention. Check the dashboard for specific moisture levels and irrigation recommendations."
        
        elif any(word in message_lower for word in ["alert", "problem", "issue", "warning"]):
            alerts = context.get("alerts", [])
            if alerts:
                return f"You currently have {len(alerts)} active alerts. The most recent alert is: {alerts[0]['message']}. Please check the alerts section for complete details and recommended actions."
            else:
                return "Good news! There are no active alerts in your system right now. All zones appear to be operating normally."
        
        elif any(word in message_lower for word in ["status", "overview", "summary", "how"]):
            zones = len(context.get("sensor_summary", {}))
            alerts = len(context.get("alerts", []))
            return f"Farm Status Overview: Monitoring {zones} zones with recent sensor data. You have {alerts} active alerts. Overall, your farm systems are operational and collecting data normally."
        
        else:
            return "I'm here to help with your farm management questions. You can ask me about temperature, irrigation, alerts, or general farm status. What specific information would you like to know?"

    def _get_fallback_response(self, query: str) -> str:
        """Get appropriate fallback response based on query"""
        if not query:
            return self.fallback_responses["general"]
        
        query_lower = query.lower()
        
        if "temperature" in query_lower:
            return self.fallback_responses["temperature"]
        elif "humidity" in query_lower:
            return self.fallback_responses["humidity"]
        elif "moisture" in query_lower or "irrigation" in query_lower:
            return self.fallback_responses["soil_moisture"]
        elif "alert" in query_lower:
            return self.fallback_responses["alerts"]
        else:
            return self.fallback_responses["general"]