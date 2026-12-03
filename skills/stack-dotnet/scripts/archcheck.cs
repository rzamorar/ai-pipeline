#:package NetArchTest.Rules@1.3.2
#:property PublishAot=false

// Clean architecture dependency check for any solution whose projects end in
// .Domain, .Application and .Infrastructure. Run after a build:
//   dotnet run archcheck.cs -- <repo root> [--forbid Namespace1,Namespace2]
using System.Reflection;
using NetArchTest.Rules;

var root = args.Length > 0 && !args[0].StartsWith("--") ? Path.GetFullPath(args[0]) : Directory.GetCurrentDirectory();
var extraForbidden = OptionValues("--forbid");
string[] infrastructureTech =
[
    "System.Net.Http", "Microsoft.AspNetCore", "Microsoft.EntityFrameworkCore", "Microsoft.Data.SqlClient",
    "Azure", "Microsoft.Azure", "Polly", "Microsoft.Extensions.Http", .. extraForbidden
];

var projects = Directory.EnumerateFiles(root, "*.csproj", SearchOption.AllDirectories)
    .Where(path => !path.Contains($"{Path.DirectorySeparatorChar}obj{Path.DirectorySeparatorChar}"))
    .Select(path => (Name: Path.GetFileNameWithoutExtension(path), Directory: Path.GetDirectoryName(path)!))
    .ToList();

var failures = 0;
var checkedLayers = 0;
foreach (var (layer, forbiddenLayers) in new[]
{
    ("Domain", new[] { "Application", "Infrastructure" }),
    ("Application", new[] { "Infrastructure" })
})
{
    foreach (var project in projects.Where(p => p.Name.EndsWith("." + layer, StringComparison.Ordinal)))
    {
        var assemblyPath = FindAssembly(project.Directory, project.Name);
        if (assemblyPath is null)
        {
            Console.WriteLine($"SKIP {project.Name}: not built (run dotnet build first).");
            continue;
        }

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

            var offenders = result.FailingTypeNames.Where(name => !name.Contains('<')).Distinct().ToList();
            if (offenders.Count == 0)
            {
                continue;
            }

            failures += offenders.Count;
            Console.WriteLine($"FAIL {project.Name} must not depend on {dependency}:");
            foreach (var name in offenders)
            {
                Console.WriteLine($"     {name}");
            }
        }
    }
}

if (checkedLayers == 0)
{
    Console.WriteLine("No *.Domain or *.Application projects found; nothing to check.");
}
else
{
    Console.WriteLine(failures == 0
        ? $"PASS {checkedLayers} layer project(s) checked."
        : $"{failures} dependency violation(s) in {checkedLayers} layer project(s).");
}

return failures == 0 ? 0 : 1;

static string? FindAssembly(string projectDirectory, string assemblyName)
{
    var bin = Path.Combine(projectDirectory, "bin");
    return Directory.Exists(bin)
        ? Directory.EnumerateFiles(bin, assemblyName + ".dll", SearchOption.AllDirectories)
            .OrderByDescending(File.GetLastWriteTimeUtc)
            .FirstOrDefault()
        : null;
}

string[] OptionValues(string name)
{
    var index = Array.IndexOf(args, name);
    return index >= 0 && index + 1 < args.Length
        ? args[index + 1].Split(',', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries)
        : [];
}
