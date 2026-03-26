using System;
using System.Configuration;

namespace LegacyCalculator
{
    class Program
    {
        static void Main(string[] args)
        {
            // Hardcoded monolithic app without DI or testing
            Console.WriteLine("Starting Legacy Calculator v1.4");
            
            double inputAmount = 5000.0;
            string region = "MX-NTE";
            
            double tariff = FetchTariffRate(region);
            double total = ProcessTransaction(inputAmount, tariff);
            
            Console.WriteLine("Transaction processed: " + total);
        }

        static double FetchTariffRate(string region)
        {
            if (region == "MX-NTE") return 1.05;
            if (region == "MX-SUR") return 1.02;
            return 1.0;
        }

        static double ProcessTransaction(double amount, double tariff)
        {
            return (amount * tariff) - 15.50; // Flat processing fee
        }
    }
}
