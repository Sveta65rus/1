using System;

namespace Glika.Summoners
{
    /// <summary>
    /// Small source-level localization helper for runtime-generated combat labels.
    /// The CI localization patch may extend this table, but the Unity source
    /// remains independently compilable without build-time file generation.
    /// </summary>
    public static class GlikaRussianLocalization
    {
        public static string Translate(string value)
        {
            if (string.IsNullOrEmpty(value))
                return value;

            string translated = value
                .Replace("INFERNO CLAW", "АДСКИЙ КОГОТЬ")
                .Replace("VERDANT RENEWAL", "ЖИВОЕ ВОЗРОЖДЕНИЕ")
                .Replace("STONE AEGIS", "КАМЕННАЯ ЭГИДА")
                .Replace("GLACIAL LOCK", "ЛЕДЯНАЯ ОКОВА")
                .Replace("CHAIN LIGHTNING", "ЦЕПНАЯ МОЛНИЯ")
                .Replace("  //  CD ", "  //  ПЕРЕЗАРЯДКА ");

            return translated;
        }
    }
}
