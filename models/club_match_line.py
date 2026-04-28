from odoo import models, fields, api
from odoo.exceptions import ValidationError

class ClubMatchLine(models.Model):
    _name = 'club.match.line'
    _description = 'Domino Match'
    _order = 'session_id, id'

    session_id = fields.Many2one(
        'club.session',
        string='Session',
        required=True,
        ondelete='cascade'
    )
    
    # Siempre son 4 jugadores (2 vs 2)
    player_1_id = fields.Many2one(
        'res.partner',
        string='Player 1',
        domain=[('is_player', '=', True)],
        required=True
    )
    player_2_id = fields.Many2one(
        'res.partner',
        string='Player 2',
        domain=[('is_player', '=', True)],
        required=True
    )
    player_3_id = fields.Many2one(
        'res.partner',
        string='Player 3',
        domain=[('is_player', '=', True)],
        required=True
    )
    player_4_id = fields.Many2one(
        'res.partner',
        string='Player 4',
        domain=[('is_player', '=', True)],
        required=True
    )
    
    # --- NUEVOS CAMPOS: Nombre de las parejas (calculados) ---
    team_1_name = fields.Char(
        string='Team 1',
        compute='_compute_team_names',
        store=True
    )
    team_2_name = fields.Char(
        string='Team 2',
        compute='_compute_team_names',
        store=True
    )
    # ---------------------------------------------------------
    
    # Modalidad de estadísticas
    stats_mode = fields.Selection([
        ('pairs', 'Pairs Mode'),
        ('individual', 'Individual Mode'),
    ], string='Statistics Mode', required=True, default='individual')
    
    # Parejas predefinidas (solo para modo pairs)
    pair_1_id = fields.Many2one(
        'club.team',
        string='Pair 1',
        domain="[('club_id', '=', parent.club_id)]"
    )
    pair_2_id = fields.Many2one(
        'club.team',
        string='Pair 2',
        domain="[('club_id', '=', parent.club_id)]"
    )
    
    # Puntuación (primero en llegar a 200)
    score_team_1 = fields.Integer(string='Team 1 Score', default=0, required=True)
    score_team_2 = fields.Integer(string='Team 2 Score', default=0, required=True)
    
    # Equipo ganador (Team 1 = players 1-2, Team 2 = players 3-4)
    winner_team = fields.Selection([
        ('1', 'Team 1'),
        ('2', 'Team 2'),
    ], string='Winner Team', compute='_compute_winner', store=True)
    
    # Campos calculados para estadísticas individuales
    winner_player_1 = fields.Boolean(
        string='Player 1 Won',
        compute='_compute_individual_stats',
        store=True
    )
    winner_player_2 = fields.Boolean(
        string='Player 2 Won',
        compute='_compute_individual_stats',
        store=True
    )
    winner_player_3 = fields.Boolean(
        string='Player 3 Won',
        compute='_compute_individual_stats',
        store=True
    )
    winner_player_4 = fields.Boolean(
        string='Player 4 Won',
        compute='_compute_individual_stats',
        store=True
    )
    
    notes = fields.Text(string='Notes')

    # --- MÉTODO: Calcular nombres de las parejas ---
    @api.depends('player_1_id', 'player_2_id', 'player_3_id', 'player_4_id')
    def _compute_team_names(self):
        """Generate team names from player names (e.g., 'Juan/Pedro')"""
        for match in self:
            # Team 1 name (players 1 & 2)
            if match.player_1_id and match.player_2_id:
                name1 = match.player_1_id.name.split()[0] if match.player_1_id.name else ''
                name2 = match.player_2_id.name.split()[0] if match.player_2_id.name else ''
                match.team_1_name = f"{name1}/{name2}"
            else:
                match.team_1_name = False
            
            # Team 2 name (players 3 & 4)
            if match.player_3_id and match.player_4_id:
                name3 = match.player_3_id.name.split()[0] if match.player_3_id.name else ''
                name4 = match.player_4_id.name.split()[0] if match.player_4_id.name else ''
                match.team_2_name = f"{name3}/{name4}"
            else:
                match.team_2_name = False
    # ----------------------------------------------------

    @api.depends('score_team_1', 'score_team_2')
    def _compute_winner(self):
        """Calculate winner team (first to 200)"""
        for match in self:
            if match.score_team_1 >= 200 and match.score_team_1 > match.score_team_2:
                match.winner_team = '1'
            elif match.score_team_2 >= 200 and match.score_team_2 > match.score_team_1:
                match.winner_team = '2'
            else:
                match.winner_team = False

    @api.depends('winner_team')
    def _compute_individual_stats(self):
        """Calculate which players won based on winner team"""
        for match in self:
            match.winner_player_1 = (match.winner_team == '1')
            match.winner_player_2 = (match.winner_team == '1')
            match.winner_player_3 = (match.winner_team == '2')
            match.winner_player_4 = (match.winner_team == '2')

    @api.onchange('pair_1_id')
    def _onchange_pair_1(self):
        """Auto-fill players from pair 1"""
        if self.pair_1_id:
            self.player_1_id = self.pair_1_id.player1_id
            self.player_2_id = self.pair_1_id.player2_id

    @api.onchange('pair_2_id')
    def _onchange_pair_2(self):
        """Auto-fill players from pair 2"""
        if self.pair_2_id:
            self.player_3_id = self.pair_2_id.player1_id
            self.player_4_id = self.pair_2_id.player2_id

    @api.constrains('player_1_id', 'player_2_id', 'player_3_id', 'player_4_id')
    def _check_players(self):
        """Validate all 4 players are different"""
        for match in self:
            players = [
                match.player_1_id.id,
                match.player_2_id.id,
                match.player_3_id.id,
                match.player_4_id.id
            ]
            if len(set(players)) != 4:
                raise ValidationError('All four players must be different.')

    @api.constrains('score_team_1', 'score_team_2')
    def _check_scores(self):
        """Validate scores"""
        for match in self:
            if match.score_team_1 < 0 or match.score_team_2 < 0:
                raise ValidationError('Scores cannot be negative.')
            if match.score_team_1 >= 200 and match.score_team_2 >= 200:
                raise ValidationError('Both teams cannot have 200+ points.')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            session = self.env['club.session'].browse(vals.get('session_id'))
            if session.state != 'draft':   # Antes era 'draft','confirmed'
                raise ValidationError('Can only add matches when the session is in Draft mode.')
        return super().create(vals_list)

    def write(self, vals):
        for record in self:
            # Solo validar si no estamos en modo skip (ej. durante la confirmación)
            if record.session_id.state != 'draft' and not self.env.context.get('skip_validation'):
                raise ValidationError('Can only modify matches when the session is in Draft mode.')
        return super().write(vals)

    def unlink(self):
        sessions = self.mapped('session_id').filtered(lambda s: s.state == 'processed')
        res = super().unlink()
        sessions.write({'state': 'draft'})
        return res
    