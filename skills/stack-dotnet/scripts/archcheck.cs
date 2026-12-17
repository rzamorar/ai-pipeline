#:package NetArchTest.Rules@1.3.2
#:property PublishAot=false

using System.Reflection;
using NetArchTest.Rules;

if (args.Length != 2 || !File.Exists(args[0]) || !File.Exists(args[1])) return 2;
var assembly = Path.GetFullPath(args[0]);
var extraForbidden = Array.Empty<string>();
string[] infrastructureTech =
[
    "System.Net.Http", "Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore", "Microsoft.Data.SqlClient",
    "Azure", "Microsoft.Azure", "Polly", "Microsoft.Extensions.Http", .. extraForbidden
];

var projects = File.ReadAllLines(args[1]).Select(name => (Name: name, File: assembly)).ToList();
var current = Path.GetFileNameWithoutExtension(assembly);
var failures = 0;
var checkedLayers = 0;
foreach (var (layer, forbiddenLayers) in new[]
{
    ("Domain", new[] { "Application", "Infrastructure" }),
    ("Application", new[] { "Infrastructure" })
})
{
    foreach (var project in projects.Where(p => p.Name == current && p.Name.EndsWith("." + layer, StringComparison.Ordinal)))
    {
        var assemblyPath = project.File;
        var prefix = project.Name[..^(layer.Length + 1)];
        var outerProjects = projects
            .Select(p => p.Name)
            .Where(name => name.StartsWith(prefix + ".", StringComparison.Ordinal)
                && !name.EndsWith(".Domain", StringComparison.Ordinal)
                && !name.EndsWith(".Application", StringComparison.Ordinal)
                && !name.Contains("Test", StringComparison.OrdinalIgnoreCase));
        var forbidden = forbiddenLayers.Select(l => $"{prefix}.{l}")
            .Concat(outerProjects)
            .Concat(infrastructureTech)
            .Distinct()
            .ToArray();

        checkedLayers++;
        var types = Types.InAssembly(Assembly.LoadFrom(assemblyPath));
        foreach (var dependency in forbidden)
        {
            var result = types.ShouldNot().HaveDependencyOn(dependency).GetResult();
            if (result.IsSuccessful)
            {
                continue;
            }

            var offenders = result.FailingTypeNames.Distinct().ToList();
            if (offenders.Count == 0) return 2;

            failures += offenders.Count;
            Console.WriteLine($"FAIL {project.Name} must not depend on {dependency}:");
            foreach (var name in offenders)
            {
                Console.WriteLine($"     {name}");
            }
        }
    }
}

if (checkedLayers == 0) return 2;
Console.WriteLine($"{failures} violations in {current}");
return failures == 0 ? 0 : 1;
