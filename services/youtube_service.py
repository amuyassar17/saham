"""
YouTube API Service for fetching educational trading videos
"""
import os
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import json

class YouTubeService:
    """Service to fetch videos from YouTube Data API v3"""
    
    BASE_URL = "https://www.googleapis.com/youtube/v3"
    
    # Default search queries for trading education
    SEARCH_QUERIES = [
        "tutorial trading saham indonesia pemula",
        "belajar analisis teknikal saham",
        "cara baca candlestick saham",
        "analisis fundamental saham indonesia",
        "money management trading saham",
        "indikator RSI MACD saham"
    ]
    
    # Recommended Indonesian trading education channels
    RECOMMENDED_CHANNELS = [
        "Ellen May",
        "Saham dari Nol",
        "Raymond Chin",
        "Felicia Putri Tjiasaka",
        "Trader Saham Indonesia"
    ]
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv('YOUTUBE_API_KEY', '').strip()
        if not self.api_key:
            raise ValueError("YouTube API key not found. Set YOUTUBE_API_KEY in .env")
    
    def search_videos(
        self,
        query: str,
        max_results: int = 10,
        order: str = "relevance",
        published_after: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for videos on YouTube
        
        Args:
            query: Search query string
            max_results: Maximum number of results (1-50)
            order: Sort order - relevance, date, viewCount, rating
            published_after: ISO 8601 date (e.g., 2024-01-01T00:00:00Z)
        
        Returns:
            List of video dictionaries
        """
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": min(max_results, 50),
            "order": order,
            "regionCode": "ID",
            "relevanceLanguage": "id",
            "key": self.api_key
        }
        
        if published_after:
            params["publishedAfter"] = published_after
        
        try:
            response = requests.get(f"{self.BASE_URL}/search", params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            videos = []
            for item in data.get("items", []):
                snippet = item.get("snippet", {})
                videos.append({
                    "id": item.get("id", {}).get("videoId"),
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", "")[:200] + "...",
                    "channel": snippet.get("channelTitle", ""),
                    "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "youtube_id": item.get("id", {}).get("videoId")
                })
            
            return videos
            
        except requests.RequestException as e:
            print(f"YouTube API error: {e}")
            return []
    
    def get_video_details(self, video_ids: List[str]) -> List[Dict]:
        """
        Get detailed information for specific videos
        
        Args:
            video_ids: List of YouTube video IDs
        
        Returns:
            List of video details including duration and view count
        """
        if not video_ids:
            return []
        
        params = {
            "part": "snippet,contentDetails,statistics",
            "id": ",".join(video_ids),
            "key": self.api_key
        }
        
        try:
            response = requests.get(f"{self.BASE_URL}/videos", params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            videos = []
            for item in data.get("items", []):
                snippet = item.get("snippet", {})
                content = item.get("contentDetails", {})
                stats = item.get("statistics", {})
                
                # Parse duration from ISO 8601 format (PT1H30M15S)
                duration = self._parse_duration(content.get("duration", ""))
                
                videos.append({
                    "id": item.get("id"),
                    "youtube_id": item.get("id"),
                    "title": snippet.get("title", ""),
                    "description": snippet.get("description", "")[:200],
                    "channel": snippet.get("channelTitle", ""),
                    "thumbnail": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                    "published_at": snippet.get("publishedAt", ""),
                    "duration": duration,
                    "view_count": int(stats.get("viewCount", 0)),
                    "like_count": int(stats.get("likeCount", 0))
                })
            
            return videos
            
        except requests.RequestException as e:
            print(f"YouTube API error: {e}")
            return []
    
    def get_education_videos(self, category: str = "all", max_per_query: int = 5) -> List[Dict]:
        """
        Get curated educational trading videos
        
        Args:
            category: Filter by category (all, teknikal, fundamental, indikator, dasar, manajemen)
            max_per_query: Max videos per search query
        
        Returns:
            List of educational videos
        """
        # Category-specific queries
        category_queries = {
            "teknikal": ["analisis teknikal saham indonesia", "support resistance saham"],
            "fundamental": ["analisis fundamental saham indonesia", "cara baca laporan keuangan"],
            "indikator": ["indikator RSI saham", "MACD trading saham", "bollinger bands saham"],
            "dasar": ["cara beli saham pemula", "belajar trading saham dari nol"],
            "manajemen": ["money management trading", "risk management saham"],
            "candlestick": ["pola candlestick saham", "cara baca candlestick trading"]
        }
        
        if category == "all":
            queries = self.SEARCH_QUERIES[:4]  # Limit to reduce API calls
        else:
            queries = category_queries.get(category, self.SEARCH_QUERIES[:2])
        
        all_videos = []
        seen_ids = set()
        
        for query in queries:
            videos = self.search_videos(query, max_results=max_per_query)
            for v in videos:
                if v["id"] not in seen_ids:
                    # Determine category based on query
                    v["category"] = self._determine_category(query)
                    all_videos.append(v)
                    seen_ids.add(v["id"])
        
        # Get detailed info for all videos
        video_ids = [v["id"] for v in all_videos if v["id"]]
        if video_ids:
            details = self.get_video_details(video_ids)
            details_map = {d["id"]: d for d in details}
            
            for v in all_videos:
                if v["id"] in details_map:
                    v.update(details_map[v["id"]])
        
        return all_videos
    
    def _parse_duration(self, duration: str) -> str:
        """Parse ISO 8601 duration to human-readable format"""
        if not duration:
            return "N/A"
        
        # Remove PT prefix
        duration = duration.replace("PT", "")
        
        hours = 0
        minutes = 0
        seconds = 0
        
        if "H" in duration:
            hours = int(duration.split("H")[0])
            duration = duration.split("H")[1]
        
        if "M" in duration:
            minutes = int(duration.split("M")[0])
            duration = duration.split("M")[1]
        
        if "S" in duration:
            seconds = int(duration.replace("S", ""))
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"
    
    def _determine_category(self, query: str) -> str:
        """Determine video category based on search query"""
        query_lower = query.lower()
        
        if "fundamental" in query_lower or "laporan keuangan" in query_lower:
            return "fundamental"
        elif "rsi" in query_lower or "macd" in query_lower or "indikator" in query_lower or "bollinger" in query_lower:
            return "indikator"
        elif "candlestick" in query_lower:
            return "teknikal"
        elif "money management" in query_lower or "risk" in query_lower:
            return "manajemen"
        elif "pemula" in query_lower or "dari nol" in query_lower or "cara beli" in query_lower:
            return "dasar"
        else:
            return "teknikal"


# Singleton instance
_youtube_service = None

def get_youtube_service() -> YouTubeService:
    """Get or create YouTube service instance"""
    global _youtube_service
    if _youtube_service is None:
        try:
            _youtube_service = YouTubeService()
        except ValueError:
            return None
    return _youtube_service
