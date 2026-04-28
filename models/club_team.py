from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ClubTeam(models.Model):
    _name = 'club.team'
    _description = 'Club Team'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    name = fields.Char(
        string='Team Name',
        required=True,
        tracking=True
    )
    code = fields.Char(
        string='Team Code',
        help='Short code for the team'
    )
    club_id = fields.Many2one(
        'res.partner',
        string='Club',
        domain=[('is_club', '=', True)],
        required=True,
        tracking=True
    )
    member_ids = fields.Many2many(
        'res.partner',
        'club_team_member_rel',
        'team_id',
        'partner_id',
        string='Team Members',
        domain=[('is_player', '=', True)],
        required=True
    )
    active = fields.Boolean(
        string='Active',
        default=True
    )
    
    # Statistics fields
    total_games_played = fields.Integer(
        string='Games Played',
        compute='_compute_team_stats',
        store=True
    )
    total_games_won = fields.Integer(
        string='Games Won',
        compute='_compute_team_stats',
        store=True
    )
    
    description = fields.Text(string='Description')
    
    # For future ELO implementation
    team_elo = fields.Float(
        string='Team ELO',
        default=1200.0,
        groups='club_management.group_club_manager'
    )

    player1_id = fields.Many2one('res.partner', string='Player 1', compute='_compute_players', store=False)
    player2_id = fields.Many2one('res.partner', string='Player 2', compute='_compute_players', store=False)
    
    @api.depends('member_ids')
    def _compute_players(self):
        for team in self:
            members = team.member_ids
            if len(members) >= 1:
                team.player1_id = members[0]
            if len(members) >= 2:
                team.player2_id = members[1]

    @api.depends('member_ids')
    def _compute_team_stats(self):
        """Calculate team statistics"""
        for team in self:
            if team.member_ids:
                MatchLine = self.env['club.match.line']
                
                # Count games played as team
                played_count = MatchLine.search_count([
                    '|',
                    ('team_1_id', '=', team.id),
                    ('team_2_id', '=', team.id)
                ])
                
                # Count games won as team
                won_count = MatchLine.search_count([
                    ('winner_id', '=', team.id),
                    ('winner_type', '=', 'team')
                ])
                
                team.total_games_played = played_count
                team.total_games_won = won_count

    @api.constrains('member_ids')
    def _check_members(self):
        """Ensure team has at least one member"""
        for team in self:
            if not team.member_ids:
                raise ValidationError('A team must have at least one member.')

    _sql_constraints = [
        ('name_club_uniq', 'unique (name, club_id)', 'Team name must be unique per club!'),
    ]

    def action_show_pair_vs_player_stats(self):
        wizard = self.env['pair.vs.player.wizard'].create({'pair_id': self.id})
        return wizard.action_compute()

    @api.depends('player1_id', 'player2_id')
    def _compute_pair_stats(self):
        """Calculate pair statistics (solo para partidas en modo pairs)"""
        for pair in self:
            if not pair.player1_id or not pair.player2_id:
                pair.total_matches = 0
                pair.total_wins = 0
                pair.total_losses = 0
                pair.win_rate = 0.0
                pair.total_points_for = 0
                pair.total_points_against = 0
                pair.points_difference = 0
                continue

        MatchLine = self.env['club.match.line']
        
        # Buscar partidas en modo pairs donde esta pareja jugó
        matches = MatchLine.search([
            ('stats_mode', '=', 'pairs'),
            '|',
            ('pair_1_id', '=', pair.id),
            ('pair_2_id', '=', pair.id)
        ])
        
        pair.total_matches = len(matches)
        
        wins = 0
        points_for = 0
        points_against = 0
        
        for match in matches:
            if match.pair_1_id.id == pair.id:
                # Jugó como Team 1
                points_for += match.score_team_1
                points_against += match.score_team_2
                if match.winner_team == '1':
                    wins += 1
            else:
                # Jugó como Team 2
                points_for += match.score_team_2
                points_against += match.score_team_1
                if match.winner_team == '2':
                    wins += 1
        
        pair.total_wins = wins
        pair.total_losses = pair.total_matches - wins
        pair.win_rate = (wins / pair.total_matches * 100) if pair.total_matches > 0 else 0.0
        pair.total_points_for = points_for
        pair.total_points_against = points_against
        pair.points_difference = points_for - points_against