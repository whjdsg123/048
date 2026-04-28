import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from contests.models import Contest, ContestRanking


class ContestRankingConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.contest_id = self.scope['url_route']['kwargs']['contest_id']
        self.group_name = f'contest_{self.contest_id}'
        
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
        
        await self.send_initial_rankings()
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': data.get('timestamp')
                }))
        except json.JSONDecodeError:
            pass
    
    async def send_initial_rankings(self):
        rankings = await self.get_contest_rankings()
        await self.send(text_data=json.dumps({
            'type': 'initial_rankings',
            'rankings': rankings
        }))
    
    @database_sync_to_async
    def get_contest_rankings(self):
        try:
            contest = Contest.objects.get(id=self.contest_id)
            rankings = ContestRanking.objects.filter(
                contest=contest
            ).select_related(
                'participation', 
                'participation__user'
            ).order_by('rank')[:100]
            
            result = []
            for ranking in rankings:
                result.append({
                    'rank': ranking.rank,
                    'user_id': ranking.participation.user.id,
                    'username': ranking.participation.user.username,
                    'nickname': ranking.participation.user.nickname or ranking.participation.user.username,
                    'total_score': ranking.total_score,
                    'total_penalty': ranking.total_penalty,
                    'solved_problems': ranking.solved_problems,
                    'problem_statuses': ranking.problem_statuses,
                })
            return result
        except Contest.DoesNotExist:
            return []
    
    async def ranking_updated(self, event):
        rankings = await self.get_contest_rankings()
        await self.send(text_data=json.dumps({
            'type': 'ranking_updated',
            'rankings': rankings,
            'timestamp': event.get('timestamp')
        }))
    
    async def submission_judged(self, event):
        await self.send(text_data=json.dumps({
            'type': 'submission_judged',
            'submission_id': event.get('submission_id'),
            'status': event.get('status'),
            'user_id': event.get('user_id'),
            'timestamp': event.get('timestamp')
        }))


class GlobalNotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.group_name = 'global_notifications'
        
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )
        
        await self.accept()
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.group_name,
            self.channel_name
        )
    
    async def receive(self, text_data):
        pass
    
    async def system_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'system_message',
            'message': event.get('message'),
            'level': event.get('level', 'info'),
            'timestamp': event.get('timestamp')
        }))
