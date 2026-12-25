      MODULE EIRMOD_NETCDF_OUTPUT
C---- Stands in for the EIRENE module of the same name (netCDF files of
C---- input block 11), which is used by some of the EIRENE routines in
C---- src_eirene. Triang writes no such files: nothing is requested, and
C---- the routines do nothing.
      USE EIRMOD_PRECISION
      IMPLICIT NONE
      PRIVATE

      PUBLIC :: EIRENE_NCOUT_ROW, EIRENE_NCOUT_ROWI,
     .          EIRENE_NCOUT_FLAGS, EIRENE_NCOUT_PAIRS,
     .          EIRENE_NCOUT_TRACK, EIRENE_NCOUT_SPUTTER

      TYPE :: ei_nc_ask_t
        LOGICAL :: TRCHST = .FALSE.
        LOGICAL :: TRCINT = .FALSE.
        LOGICAL :: TRCREF = .FALSE.
        LOGICAL :: TRCTIM = .FALSE.
      END TYPE ei_nc_ask_t

      TYPE(ei_nc_ask_t), PUBLIC, SAVE :: ncAsk
      LOGICAL, PUBLIC, SAVE :: ncQuiet = .FALSE.

      INTEGER, PARAMETER, PUBLIC :: NCT_THREAD = 1, NCT_REFBEH = 2,
     .                              NCT_REFREP = 3, NCT_AMMONIA = 4,
     .                              NCT_INPUT14 = 5, NCT_FLXSUM = 6,
     .                              NCT_FLXOLD = 7

      CONTAINS

      SUBROUTINE EIRENE_NCOUT_ROW (iTab, val, text)
      INTEGER, INTENT(IN) :: iTab
      REAL(DP), INTENT(IN) :: val(:)
      CHARACTER(LEN=*), INTENT(IN), OPTIONAL :: text
      END SUBROUTINE EIRENE_NCOUT_ROW

      SUBROUTINE EIRENE_NCOUT_ROWI (iTab, iVal, text)
      INTEGER, INTENT(IN) :: iTab, iVal(:)
      CHARACTER(LEN=*), INTENT(IN), OPTIONAL :: text
      END SUBROUTINE EIRENE_NCOUT_ROWI

      SUBROUTINE EIRENE_NCOUT_FLAGS (iTab, name, isTrue)
      INTEGER, INTENT(IN) :: iTab
      CHARACTER(LEN=*), INTENT(IN) :: name
      LOGICAL, INTENT(IN) :: isTrue(:)
      END SUBROUTINE EIRENE_NCOUT_FLAGS

      SUBROUTINE EIRENE_NCOUT_PAIRS (iTab, name, iSurf, iFirst,
     .                               val1, val2)
      INTEGER, INTENT(IN) :: iTab, iSurf, iFirst
      CHARACTER(LEN=*), INTENT(IN) :: name
      REAL(DP), INTENT(IN) :: val1(:), val2(:)
      END SUBROUTINE EIRENE_NCOUT_PAIRS

      SUBROUTINE EIRENE_NCOUT_TRACK (x, y, z, iEvent, yield, partner)
      REAL(DP), INTENT(IN) :: x, y, z
      INTEGER, INTENT(IN) :: iEvent
      REAL(DP), INTENT(IN), OPTIONAL :: yield
      INTEGER, INTENT(IN), OPTIONAL :: partner
      END SUBROUTINE EIRENE_NCOUT_TRACK

      SUBROUTINE EIRENE_NCOUT_SPUTTER (iProj, iSelf, iTarget,
     .                                 material, iAtom)
      INTEGER, INTENT(IN) :: iProj(:), iSelf(:), iTarget(:), iAtom(:)
      CHARACTER(LEN=*), INTENT(IN) :: material(:)
      END SUBROUTINE EIRENE_NCOUT_SPUTTER

      END MODULE EIRMOD_NETCDF_OUTPUT
