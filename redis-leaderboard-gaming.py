#!/usr/bin/env python3
"""
Redis Leaderboard & Gaming Application
=====================================

Comprehensive demonstration of Redis sorted sets (ZSET) for leaderboard functionality including:
- Global leaderboards with real-time ranking
- Seasonal/tournament leaderboards
- Multi-game leaderboards with different scoring systems
- Player statistics and achievements
- Matchmaking based on skill levels
- Real-time score updates and notifications
- Leaderboard analytics and insights

Features:
- Interactive gaming scenarios (Battle Royale, Racing, Puzzle Games)
- Dynamic score calculations and bonuses
- Player profiles with detailed statistics
- Tournament management with brackets
- Skill-based matchmaking
- Achievement system
- Real-time leaderboard updates
- Performance analytics

Author: Redis POC Series
Date: October 2025
"""

import redis
import json
import time
import random
import math
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import os
from dotenv import load_dotenv
from redis_entraid.cred_provider import create_from_default_azure_credential

# Load environment variables
load_dotenv()

class RedisLeaderboardDemo:
    def __init__(self):
        """Initialize Redis connection and gaming data"""
        try:
            # Redis connection setup
            redis_host = os.getenv("AZURE_REDIS_HOST", "localhost")
            redis_port = int(os.getenv("AZURE_REDIS_PORT", "6379"))
            
            print("🎮 Redis Leaderboard & Gaming System")
            print("=" * 50)
            
            print("🔗 Connecting to Azure Managed Redis...")
            print(f"   Host: {redis_host}")
            print(f"   Port: {redis_port}")
            
            if redis_host != 'localhost':
                # Use Azure Entra ID authentication for Azure Managed Redis
                credential_provider = create_from_default_azure_credential(
                    ("https://redis.azure.com/.default",),)
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    ssl=True,
                    credential_provider=credential_provider,
                    decode_responses=True,
                    socket_timeout=10,
                    socket_connect_timeout=10
                )
            else:
                # Local Redis connection
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    decode_responses=True
                )
            
            # Test connection
            self.redis_client.ping()
            print("✅ Connected to Redis successfully!")
            
            # Initialize game data
            self.games = self.get_game_definitions()
            self.current_season = "Season_2025_Q4"
            self.performance_stats = {
                'scores_updated': 0,
                'leaderboard_queries': 0,
                'players_created': 0,
                'tournaments_created': 0
            }
            
        except Exception as e:
            print(f"❌ Redis connection failed: {e}")
            print("💡 Please check your .env file and Redis configuration")
            raise

    def get_game_definitions(self) -> Dict[str, Dict]:
        """Define different game types with their scoring systems"""
        return {
            'battle_royale': {
                'name': 'Battle Royale Arena',
                'max_score': 10000,
                'score_factors': {
                    'kills': 100,
                    'placement': lambda rank, total: max(0, (total - rank + 1) * 50),
                    'survival_time': 2,  # points per second
                    'damage_dealt': 0.5
                }
            },
            'racing': {
                'name': 'Speed Racing Championship',
                'max_score': 5000,
                'score_factors': {
                    'position': lambda pos: max(0, (10 - pos) * 200),
                    'lap_time_bonus': lambda time: max(0, (120 - time) * 10),  # bonus for sub-2min laps
                    'perfect_laps': 300,
                    'overtakes': 50
                }
            },
            'puzzle': {
                'name': 'Mind Puzzle Masters',
                'max_score': 8000,
                'score_factors': {
                    'levels_completed': 200,
                    'time_bonus': lambda time: max(0, (60 - time) * 5),  # bonus for fast completion
                    'combo_multiplier': lambda combo: min(combo * 10, 500),
                    'perfect_score': 1000
                }
            },
            'strategy': {
                'name': 'Strategic Warfare',
                'max_score': 12000,
                'score_factors': {
                    'victory': 2000,
                    'units_destroyed': 20,
                    'resources_collected': 1,
                    'efficiency_bonus': lambda efficiency: min(efficiency * 50, 1000)
                }
            }
        }

    def create_demo_players(self, count: int = 20):
        """Create demo players with varied skill levels (optimized for speed)"""
        print(f"\n🎯 Creating {count} demo players...")
        
        # Player name components for realistic combinations
        first_names = ['Alex', 'Sam', 'Jordan', 'Taylor', 'Casey', 'Morgan', 'Riley', 'Avery', 'Quinn', 'Blake',
                      'Nova', 'Zara', 'Kai', 'Luna', 'Sage', 'River', 'Phoenix', 'Storm', 'Raven', 'Ace']
        
        last_names = ['Gaming', 'Pro', 'Elite', 'Master', 'Legend', 'Champion', 'Hero', 'Warrior', 'Knight', 'Phantom',
                     'Shadow', 'Thunder', 'Lightning', 'Viper', 'Dragon', 'Wolf', 'Eagle', 'Falcon', 'Hunter', 'Sniper']
        
        skill_levels = ['Beginner', 'Intermediate', 'Advanced', 'Expert', 'Master', 'Grandmaster']
        regions = ['NA-East', 'NA-West', 'EU-West', 'EU-East', 'ASIA-Pacific', 'ASIA-Southeast']
        
        for i in range(count):
            # Show progress
            if (i + 1) % 5 == 0 or i == 0:
                print(f"   Creating player {i + 1}/{count}...")
            
            # Generate player profile
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            player_id = f"{first_name}_{last_name}_{random.randint(100, 999)}"
            display_name = f"{first_name} {last_name}"
            
            # Assign skill level (weighted towards intermediate levels)
            skill_weights = [10, 25, 30, 20, 10, 5]  # Distribution weights
            skill_level = random.choices(skill_levels, weights=skill_weights)[0]
            
            player_profile = {
                'player_id': player_id,
                'display_name': display_name,
                'skill_level': skill_level,
                'region': random.choice(regions),
                'join_date': (datetime.now() - timedelta(days=random.randint(1, 365))).isoformat(),
                'total_games_played': str(random.randint(10, 1000)),
                'favorite_game': random.choice(list(self.games.keys())),
                'achievements': json.dumps([])  # Convert list to JSON string
            }
            
            # Store player profile
            self.redis_client.hset(f"player:{player_id}", mapping=player_profile)
            
            # Create name-to-ID mapping for search functionality
            self.redis_client.hset("player_names", display_name.lower(), player_id)
            
            # Generate scores for each game type
            for game_type in self.games.keys():
                # Skill level affects score distribution
                skill_multipliers = {
                    'Beginner': (0.1, 0.3),
                    'Intermediate': (0.2, 0.5),
                    'Advanced': (0.4, 0.7),
                    'Expert': (0.6, 0.85),
                    'Master': (0.75, 0.95),
                    'Grandmaster': (0.85, 1.0)
                }
                
                min_mult, max_mult = skill_multipliers[skill_level]
                max_possible = self.games[game_type]['max_score']
                
                # Generate best score for this game type (simulate multiple games but only store best)
                num_games = random.randint(5, 20)  # Reduced range
                best_score = 0
                
                for _ in range(num_games):
                    # Score improves over time (learning curve)
                    progress_factor = random.uniform(0.8, 1.2)
                    base_score = random.uniform(min_mult, max_mult) * max_possible * progress_factor
                    final_score = max(0, min(base_score, max_possible))
                    best_score = max(best_score, final_score)
                
                # Only store the best score (single Redis operation per game type)
                if best_score > 0:
                    self.update_player_score_optimized(player_id, game_type, int(best_score), num_games)
            
            self.performance_stats['players_created'] += 1
        
        print(f"✅ Created {count} demo players with game scores")

    def search_player_by_name(self, search_name: str) -> List[Dict]:
        """Search for players by display name (case-insensitive, partial matches)"""
        search_name = search_name.lower().strip()
        
        # Get all player names
        all_names = self.redis_client.hgetall("player_names")
        
        # Find matching names (partial matches supported)
        matches = []
        for display_name_lower, player_id in all_names.items():
            if search_name in display_name_lower:
                # Get player profile
                profile = self.redis_client.hgetall(f"player:{player_id}")
                if profile:
                    matches.append({
                        'player_id': player_id,
                        'display_name': profile.get('display_name', player_id),
                        'skill_level': profile.get('skill_level', 'Unknown'),
                        'region': profile.get('region', 'Unknown'),
                        'join_date': profile.get('join_date', 'Unknown')
                    })
        
        # Sort matches by display name
        matches.sort(key=lambda x: x['display_name'])
        return matches

    def get_all_player_names(self) -> List[str]:
        """Get all player display names for browsing"""
        all_names = self.redis_client.hgetall("player_names")
        player_names = []
        
        for display_name_lower, player_id in all_names.items():
            profile = self.redis_client.hgetall(f"player:{player_id}")
            if profile:
                player_names.append(profile.get('display_name', player_id))
        
        return sorted(player_names)

    def update_player_score_optimized(self, player_id: str, game_type: str, score: int, games_played: int):
        """Optimized score update for demo data creation (fewer Redis operations)"""
        timestamp = int(time.time())
        
        # Update global leaderboard for demo
        self.redis_client.zadd(f"leaderboard:global:{game_type}", {player_id: score})
        
        # Also update seasonal leaderboard for more realistic demo
        self.redis_client.zadd(f"leaderboard:season:{self.current_season}:{game_type}", {player_id: score})
        
        # Update basic player stats in batch
        stats_update = {
            f"games_played_{game_type}": str(games_played),
            f"last_played_{game_type}": str(timestamp),
            f"best_score_{game_type}": str(score)
        }
        self.redis_client.hset(f"player:{player_id}:stats", mapping=stats_update)
        
        self.performance_stats['scores_updated'] += 1

    def update_player_score(self, player_id: str, game_type: str, score: int, 
                           metadata: Optional[Dict] = None):
        """Update player score in various leaderboards"""
        timestamp = int(time.time())
        
        # Global leaderboard
        self.redis_client.zadd(f"leaderboard:global:{game_type}", {player_id: score})
        
        # Seasonal leaderboard
        self.redis_client.zadd(f"leaderboard:season:{self.current_season}:{game_type}", {player_id: score})
        
        # Daily leaderboard
        today = datetime.now().strftime("%Y-%m-%d")
        self.redis_client.zadd(f"leaderboard:daily:{today}:{game_type}", {player_id: score})
        
        # Weekly leaderboard
        week = datetime.now().strftime("%Y-W%W")
        self.redis_client.zadd(f"leaderboard:weekly:{week}:{game_type}", {player_id: score})
        
        # Update player's personal best if this is a new high score
        current_best = self.redis_client.zscore(f"leaderboard:global:{game_type}", player_id)
        if current_best is None or score > current_best:
            # Store achievement data
            achievement_data = {
                'timestamp': str(timestamp),
                'game_type': game_type,
                'score': str(score),
                'previous_best': str(current_best or 0),
                'metadata': json.dumps(metadata or {})
            }
            self.redis_client.hset(f"player:{player_id}:best:{game_type}", mapping=achievement_data)
        
        # Update player statistics
        self.redis_client.hincrby(f"player:{player_id}:stats", f"games_played_{game_type}", 1)
        self.redis_client.hset(f"player:{player_id}:stats", f"last_played_{game_type}", timestamp)
        
        self.performance_stats['scores_updated'] += 1

    def get_leaderboard(self, game_type: str, leaderboard_type: str = "global", 
                       period: str = None, limit: int = 10) -> List[Dict]:
        """Get leaderboard with player details"""
        
        # Build Redis key based on leaderboard type
        if leaderboard_type == "global":
            key = f"leaderboard:global:{game_type}"
        elif leaderboard_type == "seasonal":
            key = f"leaderboard:season:{self.current_season}:{game_type}"
        elif leaderboard_type == "daily":
            date = period or datetime.now().strftime("%Y-%m-%d")
            key = f"leaderboard:daily:{date}:{game_type}"
        elif leaderboard_type == "weekly":
            week = period or datetime.now().strftime("%Y-W%W")
            key = f"leaderboard:weekly:{week}:{game_type}"
        else:
            raise ValueError(f"Unknown leaderboard type: {leaderboard_type}")
        
        # Get top players with scores (descending order)
        top_players = self.redis_client.zrevrange(key, 0, limit - 1, withscores=True)
        
        leaderboard = []
        for rank, (player_id, score) in enumerate(top_players, 1):
            # Get player profile
            profile = self.redis_client.hgetall(f"player:{player_id}")
            if not profile:
                profile = {'display_name': player_id, 'skill_level': 'Unknown'}
            
            # Get player stats
            stats = self.redis_client.hgetall(f"player:{player_id}:stats")
            
            leaderboard.append({
                'rank': rank,
                'player_id': player_id,
                'display_name': profile.get('display_name', player_id),
                'score': int(score),
                'skill_level': profile.get('skill_level', 'Unknown'),
                'region': profile.get('region', 'Unknown'),
                'total_games': stats.get(f'games_played_{game_type}', 0),
                'last_played': stats.get(f'last_played_{game_type}', 0)
            })
        
        self.performance_stats['leaderboard_queries'] += 1
        return leaderboard

    def get_player_rank(self, player_id: str, game_type: str, leaderboard_type: str = "global") -> Dict:
        """Get detailed player ranking information"""
        if leaderboard_type == "global":
            key = f"leaderboard:global:{game_type}"
        elif leaderboard_type == "seasonal":
            key = f"leaderboard:season:{self.current_season}:{game_type}"
        else:
            key = f"leaderboard:{leaderboard_type}:{game_type}"
        
        # Get player's score and rank
        score = self.redis_client.zscore(key, player_id)
        if score is None:
            return {'error': f'Player not found in {leaderboard_type} leaderboard for {game_type}'}
        
        rank = self.redis_client.zrevrank(key, player_id)
        total_players = self.redis_client.zcard(key)
        
        # Validation: rank should never be None if score exists
        if rank is None:
            return {'error': f'Ranking data inconsistency for player {player_id}'}
        
        # Validation: rank should be within expected bounds
        if rank >= total_players:
            return {'error': f'Invalid rank {rank} for total players {total_players}'}
        
        # Get players around this player (context)
        start_rank = max(0, rank - 2)
        end_rank = min(total_players - 1, rank + 2)
        
        context_players = self.redis_client.zrevrange(key, start_rank, end_rank, withscores=True)
        
        return {
            'player_id': player_id,
            'score': int(score),
            'rank': rank + 1,  # Convert to 1-based ranking
            'total_players': total_players,
            'percentile': round((total_players - rank) / total_players * 100, 1),
            'leaderboard_type': leaderboard_type,
            'leaderboard_key': key,
            'context': [
                {
                    'rank': start_rank + i + 1,
                    'player_id': pid,
                    'score': int(s),
                    'is_current_player': pid == player_id
                }
                for i, (pid, s) in enumerate(context_players)
            ]
        }

    def create_tournament(self, tournament_name: str, game_type: str, 
                         max_participants: int = 64) -> str:
        """Create a tournament bracket"""
        tournament_id = f"tournament_{tournament_name.replace(' ', '_')}_{int(time.time())}"
        
        tournament_data = {
            'tournament_id': tournament_id,
            'name': tournament_name,
            'game_type': game_type,
            'max_participants': str(max_participants),
            'status': 'registration',
            'created_at': datetime.now().isoformat(),
            'registration_deadline': (datetime.now() + timedelta(days=7)).isoformat(),
            'prize_pool': str(random.randint(1000, 10000))
        }
        
        # Store tournament metadata
        self.redis_client.hset(f"tournament:{tournament_id}", mapping=tournament_data)
        
        # Initialize tournament leaderboard
        self.redis_client.delete(f"tournament:{tournament_id}:leaderboard")
        
        # Add to active tournaments list
        self.redis_client.sadd("tournaments:active", tournament_id)
        
        self.performance_stats['tournaments_created'] += 1
        return tournament_id

    def simulate_tournament_match(self, tournament_id: str, player1: str, player2: str) -> Dict:
        """Simulate a match between two players"""
        # Get player profiles to determine likely winner
        profile1 = self.redis_client.hgetall(f"player:{player1}")
        profile2 = self.redis_client.hgetall(f"player:{player2}")
        
        skill_levels = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Expert': 4, 'Master': 5, 'Grandmaster': 6}
        
        skill1 = skill_levels.get(profile1.get('skill_level', 'Beginner'), 1)
        skill2 = skill_levels.get(profile2.get('skill_level', 'Beginner'), 1)
        
        # Calculate win probability (higher skill = higher chance)
        prob1 = skill1 / (skill1 + skill2)
        
        # Add some randomness
        if random.random() < prob1:
            winner, loser = player1, player2
            winner_score, loser_score = random.randint(85, 100), random.randint(60, 84)
        else:
            winner, loser = player2, player1
            winner_score, loser_score = random.randint(85, 100), random.randint(60, 84)
        
        # Record match result
        match_data = {
            'winner': winner,
            'loser': loser,
            'winner_score': winner_score,
            'loser_score': loser_score,
            'timestamp': int(time.time()),
            'duration_minutes': random.randint(15, 45)
        }
        
        # Update tournament leaderboard
        self.redis_client.zadd(f"tournament:{tournament_id}:leaderboard", {winner: winner_score})
        
        return match_data

    def get_skill_based_matchmaking(self, player_id: str, game_type: str, max_matches: int = 5) -> List[Dict]:
        """Find suitable opponents based on skill level and recent performance"""
        # Get player's current score and skill level
        player_score = self.redis_client.zscore(f"leaderboard:global:{game_type}", player_id)
        if player_score is None:
            return []
        
        player_profile = self.redis_client.hgetall(f"player:{player_id}")
        player_skill = player_profile.get('skill_level', 'Intermediate')
        
        # Define skill proximity (how close skills should be for good matches)
        skill_levels = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3, 'Expert': 4, 'Master': 5, 'Grandmaster': 6}
        player_skill_num = skill_levels.get(player_skill, 2)
        
        # Get players with similar scores (within 20% range)
        score_range = player_score * 0.2
        min_score = player_score - score_range
        max_score = player_score + score_range
        
        similar_players = self.redis_client.zrangebyscore(
            f"leaderboard:global:{game_type}", 
            min_score, max_score, 
            withscores=True
        )
        
        potential_matches = []
        for candidate_id, candidate_score in similar_players:
            if candidate_id == player_id:
                continue
            
            candidate_profile = self.redis_client.hgetall(f"player:{candidate_id}")
            candidate_skill = candidate_profile.get('skill_level', 'Intermediate')
            candidate_skill_num = skill_levels.get(candidate_skill, 2)
            
            # Calculate match quality score
            skill_diff = abs(player_skill_num - candidate_skill_num)
            score_diff = abs(player_score - candidate_score)
            
            # Prefer closer skill levels and scores
            match_quality = 100 - (skill_diff * 15) - (score_diff / player_score * 30)
            
            potential_matches.append({
                'player_id': candidate_id,
                'display_name': candidate_profile.get('display_name', candidate_id),
                'skill_level': candidate_skill,
                'score': int(candidate_score),
                'score_difference': int(score_diff),
                'match_quality': round(match_quality, 1),
                'region': candidate_profile.get('region', 'Unknown')
            })
        
        # Sort by match quality and return top matches
        potential_matches.sort(key=lambda x: x['match_quality'], reverse=True)
        return potential_matches[:max_matches]

    def display_leaderboard(self, game_type: str, leaderboard_type: str = "global", limit: int = 10):
        """Display formatted leaderboard"""
        leaderboard = self.get_leaderboard(game_type, leaderboard_type, limit=limit)
        
        if not leaderboard:
            print(f"❌ No data found for {game_type} {leaderboard_type} leaderboard")
            return
        
        game_name = self.games[game_type]['name']
        print(f"\n🏆 {game_name} - {leaderboard_type.title()} Leaderboard")
        print("=" * 80)
        print(f"{'Rank':<6} {'Player':<25} {'Score':<10} {'Skill Level':<12} {'Region':<12} {'Games':<8}")
        print("-" * 80)
        
        for entry in leaderboard:
            print(f"{entry['rank']:<6} {entry['display_name'][:24]:<25} {entry['score']:<10} "
                  f"{entry['skill_level']:<12} {entry['region']:<12} {entry['total_games']:<8}")

    def interactive_demo(self):
        """Interactive demonstration of leaderboard features"""
        while True:
            print(f"\n🎮 Redis Leaderboard System - Interactive Demo")
            print("=" * 55)
            print("1. 📊 View Leaderboards")
            print("2. 🎯 Player Search & Rankings")
            print("3. 🏟️  Skill-Based Matchmaking")
            print("4. 🏆 Tournament Management")
            print("5. 📈 Simulate Live Match")
            print("6. 📋 System Statistics")
            print("7. 🔄 Reset Demo Data")
            print("8. 💡 Redis Commands Reference")
            print("9. 🚪 Exit")
            
            choice = input("\nSelect an option (1-9): ").strip()
            
            if choice == '1':
                self.leaderboard_menu()
            elif choice == '2':
                self.player_search_menu()
            elif choice == '3':
                self.matchmaking_menu()
            elif choice == '4':
                self.tournament_menu()
            elif choice == '5':
                self.simulate_live_match()
            elif choice == '6':
                self.show_system_statistics()
            elif choice == '7':
                self.reset_demo_data()
            elif choice == '8':
                self.show_redis_commands()
            elif choice == '9':
                print("\n👋 Thanks for exploring Redis Leaderboards!")
                break
            else:
                print("❌ Invalid option. Please try again.")

    def leaderboard_menu(self):
        """Leaderboard viewing menu"""
        print(f"\n📊 Leaderboard Viewer")
        print("=" * 30)
        
        # Show available games
        print("Available Games:")
        for i, (game_key, game_data) in enumerate(self.games.items(), 1):
            print(f"   {i}. {game_data['name']}")
        
        try:
            game_choice = int(input(f"\nSelect game (1-{len(self.games)}): ")) - 1
            game_key = list(self.games.keys())[game_choice]
        except (ValueError, IndexError):
            print("❌ Invalid game selection")
            return
        
        print("\nLeaderboard Types:")
        print("   1. Global (All-time)")
        print("   2. Seasonal (Current Season)")
        print("   3. Weekly")
        print("   4. Daily")
        
        try:
            type_choice = int(input("Select leaderboard type (1-4): "))
            types = ["global", "seasonal", "weekly", "daily"]
            leaderboard_type = types[type_choice - 1]
        except (ValueError, IndexError):
            print("❌ Invalid leaderboard type")
            return
        
        try:
            limit = int(input("Number of players to show (default 10): ") or "10")
        except ValueError:
            limit = 10
        
        self.display_leaderboard(game_key, leaderboard_type, limit)

    def player_search_menu(self):
        """Player search and ranking menu"""
        print(f"\n🎯 Player Search & Rankings")
        print("=" * 35)
        
        print("Options:")
        print("   1. Search player by name")
        print("   2. Browse all players")
        print("   3. Random player example")
        
        choice = input("Select option (1-3): ").strip()
        
        if choice == '1':
            search_term = input("Enter player name (partial name OK): ").strip()
            if not search_term:
                print("❌ Please enter a search term")
                return
            
            matches = self.search_player_by_name(search_term)
            if not matches:
                print(f"❌ No players found matching '{search_term}'")
                return
            
            if len(matches) == 1:
                player_id = matches[0]['player_id']
                print(f"✅ Found player: {matches[0]['display_name']}")
            else:
                print(f"\n🔍 Found {len(matches)} players matching '{search_term}':")
                for i, match in enumerate(matches, 1):
                    print(f"   {i}. {match['display_name']} ({match['skill_level']}, {match['region']})")
                
                try:
                    selection = int(input(f"\nSelect player (1-{len(matches)}): ")) - 1
                    player_id = matches[selection]['player_id']
                    print(f"✅ Selected: {matches[selection]['display_name']}")
                except (ValueError, IndexError):
                    print("❌ Invalid selection")
                    return
        
        elif choice == '2':
            all_names = self.get_all_player_names()
            if not all_names:
                print("❌ No players found. Please create demo data first.")
                return
            
            print(f"\n📋 All Players ({len(all_names)} total):")
            for i, name in enumerate(all_names, 1):
                print(f"   {i}. {name}")
            
            try:
                selection = int(input(f"\nSelect player (1-{len(all_names)}): ")) - 1
                selected_name = all_names[selection]
                matches = self.search_player_by_name(selected_name)
                if matches:
                    player_id = matches[0]['player_id']
                    print(f"✅ Selected: {selected_name}")
                else:
                    print("❌ Player not found")
                    return
            except (ValueError, IndexError):
                print("❌ Invalid selection")
                return
        
        elif choice == '3':
            all_names = self.get_all_player_names()
            if not all_names:
                print("❌ No players found. Please create demo data first.")
                return
            
            selected_name = random.choice(all_names)
            matches = self.search_player_by_name(selected_name)
            if matches:
                player_id = matches[0]['player_id']
                print(f"🎲 Randomly selected: {selected_name}")
            else:
                print("❌ Error finding random player")
                return
        
        else:
            print("❌ Invalid option")
            return
        
        # Show player profile
        profile = self.redis_client.hgetall(f"player:{player_id}")
        if not profile:
            print(f"❌ Player {player_id} not found")
            return
        
        print(f"\n👤 Player Profile: {profile.get('display_name', player_id)}")
        print(f"   Player ID: {player_id}")
        print(f"   Skill Level: {profile.get('skill_level', 'Unknown')}")
        print(f"   Region: {profile.get('region', 'Unknown')}")
        print(f"   Member Since: {profile.get('join_date', 'Unknown')}")
        
        # Show rankings for each game
        print(f"\n🏆 Rankings (Global Leaderboard):")
        for game_key, game_data in self.games.items():
            rank_info = self.get_player_rank(player_id, game_key, "global")
            if 'error' not in rank_info:
                print(f"   {game_data['name']}: Rank #{rank_info['rank']}/{rank_info['total_players']} "
                      f"(Score: {rank_info['score']:,}, Top {rank_info['percentile']}%)")
            else:
                print(f"   {game_data['name']}: {rank_info['error']}")
        
        # Optional: Show seasonal rankings if they exist
        print(f"\n🏆 Seasonal Rankings ({self.current_season}):")
        for game_key, game_data in self.games.items():
            rank_info = self.get_player_rank(player_id, game_key, "seasonal")
            if 'error' not in rank_info:
                print(f"   {game_data['name']}: Rank #{rank_info['rank']}/{rank_info['total_players']} "
                      f"(Score: {rank_info['score']:,}, Top {rank_info['percentile']}%)")
            else:
                print(f"   {game_data['name']}: Not available (no seasonal data)")

    def matchmaking_menu(self):
        """Skill-based matchmaking demonstration"""
        print(f"\n🏟️  Skill-Based Matchmaking")
        print("=" * 35)
        
        print("Options:")
        print("   1. Search player by name for matchmaking")
        print("   2. Random player matchmaking example")
        
        choice = input("Select option (1-2): ").strip()
        
        player_id = None
        if choice == '1':
            search_term = input("Enter player name: ").strip()
            if not search_term:
                print("❌ Please enter a search term")
                return
            
            matches = self.search_player_by_name(search_term)
            if not matches:
                print(f"❌ No players found matching '{search_term}'")
                return
            
            if len(matches) == 1:
                player_id = matches[0]['player_id']
                print(f"✅ Found player: {matches[0]['display_name']}")
            else:
                print(f"\n🔍 Found {len(matches)} players:")
                for i, match in enumerate(matches, 1):
                    print(f"   {i}. {match['display_name']}")
                
                try:
                    selection = int(input(f"\nSelect player (1-{len(matches)}): ")) - 1
                    player_id = matches[selection]['player_id']
                except (ValueError, IndexError):
                    print("❌ Invalid selection")
                    return
        
        elif choice == '2':
            all_names = self.get_all_player_names()
            if not all_names:
                print("❌ No players found. Please create demo data first.")
                return
            
            selected_name = random.choice(all_names)
            matches = self.search_player_by_name(selected_name)
            if matches:
                player_id = matches[0]['player_id']
                print(f"🎲 Randomly selected: {selected_name}")
            else:
                print("❌ Error finding random player")
                return
        
        else:
            print("❌ Invalid option")
            return
        
        profile = self.redis_client.hgetall(f"player:{player_id}")
        print(f"🎯 Finding matches for: {profile.get('display_name', player_id)}")
        print(f"   Skill Level: {profile.get('skill_level', 'Unknown')}")
        
        # Show matchmaking for each game
        for game_key, game_data in self.games.items():
            print(f"\n🎮 {game_data['name']} Matchmaking:")
            matches = self.get_skill_based_matchmaking(player_id, game_key)
            
            if matches:
                print(f"{'Opponent':<25} {'Skill Level':<12} {'Score Diff':<12} {'Match Quality':<12} {'Region'}")
                print("-" * 75)
                for match in matches:
                    print(f"{match['display_name'][:24]:<25} {match['skill_level']:<12} "
                          f"{match['score_difference']:<12} {match['match_quality']:<12} {match['region']}")
            else:
                print("   No suitable opponents found")

    def tournament_menu(self):
        """Tournament management menu"""
        print(f"\n🏆 Tournament Management")
        print("=" * 30)
        
        print("Options:")
        print("   1. Create New Tournament")
        print("   2. View Active Tournaments")
        print("   3. Simulate Tournament Match")
        
        choice = input("Select option (1-3): ").strip()
        
        if choice == '1':
            tournament_name = input("Tournament name: ").strip() or f"Championship_{random.randint(100, 999)}"
            
            print("\nSelect game type:")
            for i, (game_key, game_data) in enumerate(self.games.items(), 1):
                print(f"   {i}. {game_data['name']}")
            
            try:
                game_choice = int(input(f"Select game (1-{len(self.games)}): ")) - 1
                game_key = list(self.games.keys())[game_choice]
            except (ValueError, IndexError):
                print("❌ Invalid game selection")
                return
            
            tournament_id = self.create_tournament(tournament_name, game_key)
            print(f"✅ Tournament created: {tournament_id}")
            
        elif choice == '2':
            active_tournaments = self.redis_client.smembers("tournaments:active")
            if not active_tournaments:
                print("❌ No active tournaments found")
                return
            
            print(f"\n🏆 Active Tournaments:")
            for tournament_id in active_tournaments:
                tournament_data = self.redis_client.hgetall(f"tournament:{tournament_id}")
                if tournament_data:
                    print(f"   • {tournament_data.get('name', tournament_id)}")
                    print(f"     Game: {tournament_data.get('game_type', 'Unknown')}")
                    print(f"     Prize Pool: ${tournament_data.get('prize_pool', 0)}")
                    print(f"     Status: {tournament_data.get('status', 'Unknown')}")
        
        elif choice == '3':
            print("Tournament match simulation requires tournament setup.")
            print("This would simulate matches between registered players.")

    def simulate_live_match(self):
        """Simulate a live gaming match with real-time updates"""
        print(f"\n📈 Live Match Simulation")
        print("=" * 30)
        
        # Get random players
        all_names = self.get_all_player_names()
        if len(all_names) < 2:
            print("❌ Need at least 2 players for a match")
            return
        
        # Select two random players
        selected_names = random.sample(all_names, 2)
        
        # Get player IDs
        matches1 = self.search_player_by_name(selected_names[0])
        matches2 = self.search_player_by_name(selected_names[1])
        
        if not matches1 or not matches2:
            print("❌ Error finding players for match")
            return
        
        player1 = matches1[0]['player_id']
        player2 = matches2[0]['player_id']
        game_type = random.choice(list(self.games.keys()))
        
        profile1 = self.redis_client.hgetall(f"player:{player1}")
        profile2 = self.redis_client.hgetall(f"player:{player2}")
        
        print(f"🎮 Live Match: {self.games[game_type]['name']}")
        print(f"   Player 1: {profile1.get('display_name', player1)} ({profile1.get('skill_level', 'Unknown')})")
        print(f"   Player 2: {profile2.get('display_name', player2)} ({profile2.get('skill_level', 'Unknown')})")
        
        print(f"\n⏱️  Match Progress:")
        
        # Simulate match progress
        for i in range(5):
            time.sleep(1)  # Simulate real-time updates
            progress = (i + 1) * 20
            score1 = random.randint(50, 100) * (i + 1) / 5
            score2 = random.randint(50, 100) * (i + 1) / 5
            
            print(f"   {progress}% - {profile1.get('display_name', player1)[:15]}: {int(score1):<8} "
                  f"{profile2.get('display_name', player2)[:15]}: {int(score2)}")
        
        # Determine winner and update scores
        final_score1 = int(score1 * random.uniform(0.9, 1.1))
        final_score2 = int(score2 * random.uniform(0.9, 1.1))
        
        winner = player1 if final_score1 > final_score2 else player2
        winner_score = max(final_score1, final_score2)
        
        print(f"\n🏆 Match Result:")
        print(f"   Winner: {self.redis_client.hget(f'player:{winner}', 'display_name') or winner}")
        print(f"   Final Score: {winner_score}")
        
        # Update leaderboards
        self.update_player_score(winner, game_type, winner_score)
        print(f"   ✅ Leaderboards updated!")

    def show_system_statistics(self):
        """Display system performance statistics"""
        print(f"\n📋 System Statistics")
        print("=" * 25)
        
        print(f"Performance Metrics:")
        print(f"   • Scores Updated: {self.performance_stats['scores_updated']:,}")
        print(f"   • Leaderboard Queries: {self.performance_stats['leaderboard_queries']:,}")
        print(f"   • Players Created: {self.performance_stats['players_created']:,}")
        print(f"   • Tournaments Created: {self.performance_stats['tournaments_created']:,}")
        
        print(f"\nRedis Statistics:")
        info = self.redis_client.info()
        print(f"   • Connected Clients: {info.get('connected_clients', 'N/A')}")
        print(f"   • Total Keys: {info.get('db0', {}).get('keys', 'N/A')}")
        print(f"   • Memory Usage: {info.get('used_memory_human', 'N/A')}")
        
        print(f"\nLeaderboard Sizes by Game:")
        for game_key, game_data in self.games.items():
            print(f"\n   🎮 {game_data['name']}:")
            global_size = self.redis_client.zcard(f"leaderboard:global:{game_key}")
            seasonal_size = self.redis_client.zcard(f"leaderboard:season:{self.current_season}:{game_key}")
            
            # Check for daily and weekly leaderboards
            today = datetime.now().strftime("%Y-%m-%d")
            week = datetime.now().strftime("%Y-W%W")
            daily_size = self.redis_client.zcard(f"leaderboard:daily:{today}:{game_key}")
            weekly_size = self.redis_client.zcard(f"leaderboard:weekly:{week}:{game_key}")
            
            print(f"     • Global: {global_size} players")
            print(f"     • Seasonal ({self.current_season}): {seasonal_size} players")
            print(f"     • Daily ({today}): {daily_size} players")
            print(f"     • Weekly ({week}): {weekly_size} players")
        
        # Show total player count
        total_players = len(self.redis_client.hgetall("player_names"))
        print(f"\n   👥 Total Players Created: {total_players}")
        
        # Validate data consistency
        print(f"\n🔍 Data Validation:")
        for game_key in self.games.keys():
            global_size = self.redis_client.zcard(f"leaderboard:global:{game_key}")
            if global_size != total_players and total_players > 0:
                print(f"   ⚠️  {game_key}: Global leaderboard has {global_size} players, expected {total_players}")
            else:
                print(f"   ✅ {game_key}: Data consistent ({global_size} players)")

    def reset_demo_data(self):
        """Reset all demo data"""
        print(f"\n🔄 Reset Demo Data")
        print("=" * 20)
        
        confirm = input("Are you sure you want to reset all data? (yes/no): ").strip().lower()
        if confirm != 'yes':
            print("❌ Reset cancelled")
            return
        
        print("🗑️  Clearing Redis data...")
        
        # Clear all demo-related keys
        patterns = [
            "player:*",
            "leaderboard:*",
            "tournament:*",
            "tournaments:*",
            "player_names"
        ]
        
        total_deleted = 0
        for pattern in patterns:
            keys = list(self.redis_client.scan_iter(pattern))
            if keys:
                deleted = self.redis_client.delete(*keys)
                total_deleted += deleted
        
        print(f"✅ Cleared {total_deleted} keys")
        
        # Reset performance stats
        self.performance_stats = {
            'scores_updated': 0,
            'leaderboard_queries': 0,
            'players_created': 0,
            'tournaments_created': 0
        }
        
        # Recreate demo data
        print("🎯 Creating fresh demo data...")
        self.create_demo_players(20)
        print("✅ Demo data reset complete!")

    def show_redis_commands(self):
        """Show Redis commands used in leaderboard system"""
        print(f"\n💡 Redis Commands Reference")
        print("=" * 35)
        print("""
🔥 Sorted Set (ZSET) Commands for Leaderboards:

ZADD key score member     ➤ Add player score to leaderboard
  Example: ZADD leaderboard:global:battle_royale 9500 "Alex_Gaming_123"

ZREVRANGE key start stop  ➤ Get top players (high to low scores)
  Example: ZREVRANGE leaderboard:global:battle_royale 0 9

ZREVRANK key member       ➤ Get player's rank (0-based)
  Example: ZREVRANK leaderboard:global:battle_royale "Alex_Gaming_123"

ZSCORE key member         ➤ Get player's score
  Example: ZSCORE leaderboard:global:battle_royale "Alex_Gaming_123"

ZCARD key                 ➤ Get total number of players
  Example: ZCARD leaderboard:global:battle_royale

ZRANGEBYSCORE key min max ➤ Get players within score range
  Example: ZRANGEBYSCORE leaderboard:global:battle_royale 8000 10000

🏪 Hash Commands for Player Data:

HSET key field value      ➤ Store player profile data
  Example: HSET player:Alex_Gaming_123 display_name "Alex Gaming"

HGETALL key               ➤ Get all player profile fields
  Example: HGETALL player:Alex_Gaming_123

HINCRBY key field incr    ➤ Increment player statistics
  Example: HINCRBY player:Alex_Gaming_123:stats games_played_battle_royale 1

🔍 Name Search Commands:

HSET player_names name id ➤ Store name-to-ID mapping
  Example: HSET player_names "alex gaming" "Alex_Gaming_123"

HGETALL player_names      ➤ Get all player names for search
  Example: HGETALL player_names

📊 Key Patterns Used:
• leaderboard:global:{game_type}              ➤ All-time rankings
• leaderboard:season:{season}:{game_type}     ➤ Seasonal rankings  
• leaderboard:daily:{date}:{game_type}        ➤ Daily rankings
• player:{player_id}                          ➤ Player profiles
• player:{player_id}:stats                    ➤ Player statistics
• player_names                                ➤ Name-to-ID mapping for search
• tournament:{tournament_id}:leaderboard      ➤ Tournament rankings
        """)

def main():
    """Main execution function"""
    try:
        # Initialize the leaderboard system
        demo = RedisLeaderboardDemo()
        
        # Create demo data
        print("\n🎯 Setting up demo environment...")
        demo.create_demo_players(20)
        
        print(f"\n🎮 Redis Leaderboard System Ready!")
        print(f"   • {len(demo.games)} game types configured")
        print(f"   • 20 demo players with optimized game history")
        print(f"   • Multiple leaderboard types (global, seasonal, daily, weekly)")
        print(f"   • Tournament system available")
        print(f"   • Skill-based matchmaking enabled")
        print(f"   • 🆕 Player search by name functionality")
        
        # Start interactive demo
        demo.interactive_demo()
        
    except KeyboardInterrupt:
        print(f"\n\n👋 Demo interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print(f"💡 Please check your Redis connection and configuration")

if __name__ == "__main__":
    main()