from odoo import models, fields, api
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_player = fields.Boolean(
        string='Is Player',
        help='Check if this contact is a player'
    )
    is_club = fields.Boolean(
        string='Is Club',
        help='Check if this contact is a club/organizer'
    )
    
    logo = fields.Binary(string='Club Logo', attachment=True)
    phone = fields.Char(string='Phone')  # Ya existe
    email = fields.Char(string='Email')  # Ya existe
    website = fields.Char(string='Website')  # Ya existe
    description = fields.Text(string='Description')
    meeting_hours = fields.Char(string='Meeting Hours', help='Regular playing hours')
    tables_count = fields.Integer(string='Number of Tables', default=4)

    session_count = fields.Integer(
        string='Total Sessions',
        compute='_compute_club_stats',
        
    )
    total_matches = fields.Integer(
        string='Total Matches',
        compute='_compute_club_stats',
        
    )
    player_count = fields.Integer(
        string='Players',
        compute='_compute_club_stats',
        
    )
    last_session_date = fields.Date(
        string='Last Session',
        compute='_compute_club_stats',
        store=True
    )
    last_activity = fields.Char(
        string='Last Activity',
        compute='_compute_club_stats',
        store=True
    )

    # Player specific fields
    club_elo = fields.Float(
        string='Club ELO',
        help='ELO rating for club games (for future implementation)',
        default=1200.0,
        groups='club_management.group_club_manager'
    )
    
    # --- CAMPOS DE ESTADÍSTICAS (AÑADIDOS) ---
    total_games_played = fields.Integer(
        string='Total Games Played',
        compute='_compute_game_statistics',
        help='Total number of games played',
        store=True
    )
    total_games_won = fields.Integer(
        string='Total Games Won',
        compute='_compute_game_statistics',
        help='Total number of games won',
        store=True
    )
    total_games_lost = fields.Integer(
        string='Total Games Lost',
        compute='_compute_game_statistics',
        help='Total number of games lost',
        store=True
    )
    win_rate = fields.Float(
        string='Win Rate',
        compute='_compute_game_statistics',
        help='Win percentage',
        store=True
    )
    total_points_for = fields.Integer(
        string='Points For',
        compute='_compute_game_statistics',
        help='Total points scored',
        store=True
    )
    total_points_against = fields.Integer(
        string='Points Against',
        compute='_compute_game_statistics',
        help='Total points received',
        store=True
    )
    points_difference = fields.Integer(
        string='Points Difference',
        compute='_compute_game_statistics',
        help='Points for minus points against',
        store=True
    )
    # ----------------------------------------
    
    # Club specific fields
    session_ids = fields.One2many(
        'club.session',
        'club_id',
        string='Sessions',
        context={'active_test': False}
    )
    player_ids = fields.Many2many(
        'res.partner',
        'club_player_rel',
        'club_id',
        'player_id',
        string='Club Players',
        domain=[('is_player', '=', True)],
        help='Players associated with this club'
    )

    # Club specific fields (añadir después de player_ids)
    club_ids = fields.Many2many(
        'res.partner',
        'club_player_rel',
        'player_id',
        'club_id',
        string='Clubs',
        help='Clubs this player belongs to'
    )

    @api.depends('is_club', 'session_ids', 'session_ids.match_line_ids', 'player_ids')
    def _compute_club_stats(self):
        """Calcular estadísticas rápidas para clubes"""
        for partner in self:
            if not partner.is_club:
                partner.session_count = 0
                partner.total_matches = 0
                partner.player_count = 0
                partner.last_session_date = False
                partner.last_activity = 'No activity'
                continue
            
            # Sesiones
            partner.session_count = len(partner.session_ids)
            
            # Total de partidas
            matches = 0
            for session in partner.session_ids:
                matches += len(session.match_line_ids)
            partner.total_matches = matches
            
            # Número de jugadores
            partner.player_count = len(partner.player_ids)
            
            # Última sesión
            if partner.session_ids:
                last_session = partner.session_ids.sorted(key=lambda s: s.date, reverse=True)[0]
                partner.last_session_date = last_session.date
                
                # Calcular "última actividad" (hace X días)
                if last_session.date:
                    from datetime import date, timedelta
                    days_ago = (date.today() - last_session.date).days
                    if days_ago == 0:
                        partner.last_activity = 'Today'
                    elif days_ago == 1:
                        partner.last_activity = 'Yesterday'
                    elif days_ago < 7:
                        partner.last_activity = f'{days_ago} days ago'
                    elif days_ago < 30:
                        weeks = days_ago // 7
                        partner.last_activity = f'{weeks} week{"s" if weeks > 1 else ""} ago'
                    else:
                        months = days_ago // 30
                        partner.last_activity = f'{months} month{"s" if months > 1 else ""} ago'
            else:
                partner.last_activity = 'No sessions yet'

    @api.depends('is_player')
    def _compute_game_statistics(self):
        """Calculate comprehensive game statistics for players"""
        MatchLine = self.env['club.match.line']
        
        for partner in self:
            # Inicializar todos los campos a 0 por defecto
            partner.total_games_played = 0
            partner.total_games_won = 0
            partner.total_games_lost = 0
            partner.win_rate = 0.0
            partner.total_points_for = 0
            partner.total_points_against = 0
            partner.points_difference = 0
            
            if not partner.is_player:
                continue

            # Buscar todas las partidas donde participó
            matches = MatchLine.search([
                '|', '|', '|',
                ('player_1_id', '=', partner.id),
                ('player_2_id', '=', partner.id),
                ('player_3_id', '=', partner.id),
                ('player_4_id', '=', partner.id)
            ])
            
            partner.total_games_played = len(matches)
            
            # Calcular victorias y puntos
            wins = 0
            points_for = 0
            points_against = 0
            
            for match in matches:
                # Determinar en qué equipo jugó
                if match.player_1_id.id == partner.id or match.player_2_id.id == partner.id:
                    # Jugó en Team 1
                    points_for += match.score_team_1
                    points_against += match.score_team_2
                    if match.winner_team == '1':
                        wins += 1
                else:
                    # Jugó en Team 2
                    points_for += match.score_team_2
                    points_against += match.score_team_1
                    if match.winner_team == '2':
                        wins += 1
            
            partner.total_games_won = wins
            partner.total_games_lost = partner.total_games_played - wins
            partner.win_rate = (wins / partner.total_games_played) if partner.total_games_played > 0 else 0.0
            partner.total_points_for = points_for
            partner.total_points_against = points_against
            partner.points_difference = points_for - points_against
            _logger.warning("Jugador %s: partidas=%d, wins=%d", partner.name, partner.total_games_played, wins)
        

    @api.constrains('is_player', 'is_club')
    def _check_player_club(self):
        """Ensure a contact cannot be both player and club"""
        for partner in self:
            if partner.is_player and partner.is_club:
                raise ValidationError(
                    'A contact cannot be both a player and a club. '
                    'Please select only one type.'
                )

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        # Por defecto, no es compañía cuando se crea desde Players
        res.setdefault('is_company', False)
        return res
    
    @api.onchange('is_player')
    def _onchange_is_player(self):
        """Cuando se marca como jugador, asegurar que no sea compañía"""
        if self.is_player:
            self.is_company = False
            self.company_type = 'person'
    
    @api.constrains('is_player', 'is_company')
    def _check_player_company(self):
        """Validar que un jugador no sea compañía"""
        for record in self:
            if record.is_player and record.is_company:
                raise ValidationError('A player cannot be a company.')

    def action_view_sessions(self):
        """Método para ver sesiones del club desde kanban"""
        self.ensure_one()
        return {
        'type': 'ir.actions.act_window',
        'name': 'Sessions',
        'res_model': 'club.session',
        'view_mode': 'list,form',
        'domain': [('club_id', '=', self.id)],
        'context': {'default_club_id': self.id},
        }

    def action_create_player(self):
        """Método para crear un nuevo jugador desde el formulario del club"""
        return {
            'type': 'ir.actions.act_window',
            'name': 'New Player',
            'res_model': 'res.partner',
            'view_mode': 'form',
            'target': 'new',
            'context': {'default_is_player': True, 'default_is_company': False},
        }

    def action_show_player_vs_player_stats(self):
        wizard = self.env['player.vs.player.wizard'].create({'player_id': self.id})
        return wizard.action_compute()

    def action_refresh_club_players_stats(self):
        self.ensure_one()
        players = self.player_ids
        if players:
            players._compute_game_statistics()
        # Verificar que las vistas existen
        try:
            list_view = self.env.ref('club_management.view_club_players_tree_stats')
            kanban_view = self.env.ref('club_management.view_club_players_kanban')
            form_view = self.env.ref('base.view_partner_form')
            _logger.warning("Vistas encontradas: list=%s, kanban=%s, form=%s", list_view.id, kanban_view.id, form_view.id)
        except Exception as e:
            _logger.warning("Error al obtener vistas: %s", e)
        return {
            'type': 'ir.actions.act_window',
            'name': 'Players',
            'res_model': 'res.partner',
            'view_mode': 'list,kanban,form',
            'domain': [('is_player', '=', True), ('id', 'in', self.player_ids.ids)],  # usa player_ids directamente
            'context': {'default_is_player': True, 'default_is_company': False},
            'target': 'current',
            'view_id': self.env.ref('club_management.view_club_players_tree_stats').id,  # vista lista por defecto
            'views': [
                (self.env.ref('club_management.view_club_players_tree_stats').id, 'list'),
                (self.env.ref('club_management.view_club_players_kanban').id, 'kanban'),
                (self.env.ref('base.view_partner_form').id, 'form'),
            ],
        }