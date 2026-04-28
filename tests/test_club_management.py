from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from datetime import date, timedelta

class TestClubManagement(TransactionCase):

    def setUp(self):
        super().setUp()
        # Create test club
        self.club = self.env['res.partner'].create({
            'name': 'Test Club',
            'is_club': True,
            'email': 'club@test.com'
        })
        
        # Create test players
        self.player1 = self.env['res.partner'].create({
            'name': 'Player 1',
            'is_player': True,
            'email': 'player1@test.com'
        })
        self.player2 = self.env['res.partner'].create({
            'name': 'Player 2',
            'is_player': True,
            'email': 'player2@test.com'
        })
        self.player3 = self.env['res.partner'].create({
            'name': 'Player 3',
            'is_player': True,
            'email': 'player3@test.com'
        })
        self.player4 = self.env['res.partner'].create({
            'name': 'Player 4',
            'is_player': True,
            'email': 'player4@test.com'
        })

    def test_create_session(self):
        """Test creating a game session"""
        session = self.env['club.session'].create({
            'name': 'Test Session',
            'date': date.today(),
            'club_id': self.club.id,
        })
        self.assertEqual(session.state, 'draft')
        self.assertEqual(session.total_matches, 0)

    def test_create_singles_match(self):
        """Test creating a singles match"""
        session = self.env['club.session'].create({
            'name': 'Test Session',
            'date': date.today(),
            'club_id': self.club.id,
        })
        
        match = self.env['club.match.line'].create({
            'session_id': session.id,
            'match_type': 'singles',
            'player_1_id': self.player1.id,
            'player_2_id': self.player2.id,
            'score_1': 21,
            'score_2': 15,
        })
        
        self.assertTrue(match.winner_id)
        self.assertEqual(match.winner_type, 'player')
        self.assertEqual(match.winner_id.id, self.player1.id)

    def test_doubles_match_validation(self):
        """Test doubles match validation"""
        session = self.env['club.session'].create({
            'name': 'Test Session',
            'date': date.today(),
            'club_id': self.club.id,
        })
        
        # This should work
        match = self.env['club.match.line'].create({
            'session_id': session.id,
            'match_type': 'doubles',
            'player_1_id': self.player1.id,
            'player_1_partner_id': self.player2.id,
            'player_2_id': self.player3.id,
            'player_2_partner_id': self.player4.id,
            'score_1': 21,
            'score_2': 15,
        })
        
        # This should fail (duplicate player)
        with self.assertRaises(ValidationError):
            self.env['club.match.line'].create({
                'session_id': session.id,
                'match_type': 'doubles',
                'player_1_id': self.player1.id,
                'player_1_partner_id': self.player2.id,
                'player_2_id': self.player1.id,  # Same as player 1
                'player_2_partner_id': self.player3.id,
                'score_1': 21,
                'score_2': 15,
            })

    def test_team_creation(self):
        """Test team creation"""
        team = self.env['club.team'].create({
            'name': 'Dream Team',
            'code': 'DT',
            'club_id': self.club.id,
            'member_ids': [(6, 0, [self.player1.id, self.player2.id])]
        })
        
        self.assertEqual(len(team.member_ids), 2)
        self.assertIn(self.player1, team.member_ids)
        self.assertIn(self.player2, team.member_ids)

    def test_player_statistics(self):
        """Test player statistics calculation"""
        session = self.env['club.session'].create({
            'name': 'Test Session',
            'date': date.today(),
            'club_id': self.club.id,
        })
        
        # Create a match where player1 wins
        self.env['club.match.line'].create({
            'session_id': session.id,
            'match_type': 'singles',
            'player_1_id': self.player1.id,
            'player_2_id': self.player2.id,
            'score_1': 21,
            'score_2': 15,
        })
        
        # Confirm session to trigger statistics update
        session.action_confirm()
        
        # Refresh player data
        self.player1.refresh()
        self.player2.refresh()
        
        self.assertEqual(self.player1.total_games_played, 1)
        self.assertEqual(self.player1.total_games_won, 1)
        self.assertEqual(self.player1.win_rate, 100.0)
        
        self.assertEqual(self.player2.total_games_played, 1)
        self.assertEqual(self.player2.total_games_won, 0)
        self.assertEqual(self.player2.win_rate, 0.0)