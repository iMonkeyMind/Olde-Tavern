%% Living Engine — pure Stage-1 state record.
%% Residual-honest: NO continuous personality magnitudes as load-bearing identity.
%% `surface` is OPTIONAL enrichment (e.g. Fi metrics P, D, kappa, style_pole).
%% It is NEVER read by any pure rule and is excluded from pure_projection/1.

-record(state, {
    rotation                 :: atom(),          %% TIM (one of 16)
    positions                :: #{pos_integer() => map()},  %% 1..8, locked access props + element
    cape_phase = release     :: release | leadership_st_tm | reversion | reownership,
    shell_signs = []         :: [term()],        %% residual Shell signs (non-conductive marks)
    altitude   = 0           :: non_neg_integer(),%% radial developmental ring (ascending only)
    domain_content = #{}     :: map(),           %% residual #1 active domain-pair content
    surface = undefined      :: undefined | map()%% optional surface enrichment, never identity
}).
