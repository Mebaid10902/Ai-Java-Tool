"""
FIXED: Search for Method Calls in Qdrant and Neo4j
Correctly handles Qdrant's actual payload structure

Usage:
    python search_method_calls_FIXED.py "changeProfile"
    python search_method_calls_FIXED.py "updateUser" WaivingFeesManagement
"""

import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from typing import List, Dict, Any
import json


def print_section(title: str):
    """Print section header"""
    print("\n" + "=" * 80)
    print(f"  {title}")
    print("=" * 80)


def print_result(icon: str, label: str, value: Any):
    """Print a result line"""
    print(f"{icon} {label}: {value}")


# ========================================
# QDRANT SEARCH - FIXED
# ========================================

def search_qdrant_for_method_calls(method_name: str, project: str = None) -> Dict[str, Any]:
    """
    FIXED: Search Qdrant using correct payload structure.
    
    The issue was:
    - OLD: Searching for 'method_calls' field (doesn't exist)
    - NEW: Using search_method_calls() which queries the actual structure
    """
    print_section(f"SEARCHING QDRANT FOR '{method_name}'")
    
    try:
        from clients.qdrant_client import get_ultimate_qdrant_client
        vector_db = get_ultimate_qdrant_client()
        
        print_result("✓", "Qdrant client", "Connected")
        
        # Get projects
        projects = vector_db.list_projects()
        if not projects:
            print_result("⚠", "Projects", "No projects found in Qdrant")
            return {"error": "No projects in Qdrant"}
        
        # Use specified project or first available
        search_project = project if project else projects[0]
        print_result("📁", "Searching project", search_project)
        print()
        
        results = {
            "project": search_project,
            "method_name": method_name,
            "classes_containing_method": [],
            "method_calls_found": [],
            "total_calls": 0
        }
        
        # ===================================================================
        # FIX 1: Use the actual search_method_calls() function from Qdrant
        # ===================================================================
        print("🔍 Search 1: Using Qdrant's search_method_calls()...")
        
        try:
            # This uses the ACTUAL method from your Qdrant client
            method_calls = vector_db.search_method_calls(
                method_name=method_name,
                project=search_project
            )
            
            print(f"  ✓ Found {len(method_calls)} method call records")
            
            for call in method_calls:
                results["method_calls_found"].append(call)
                results["total_calls"] += 1
                
                # Display the call
                caller_class = call.get('caller_class', 'Unknown')
                caller_method = call.get('caller_method', 'Unknown')
                callee_method = call.get('callee_method', 'Unknown')
                callee_type = call.get('callee_type', 'Unknown')
                line_number = call.get('line_number', 0)
                is_async = call.get('is_async', False)
                
                print(f"  ✓ {caller_class}.{caller_method}()")
                print(f"    ├─ Calls: {callee_type}.{callee_method}()")
                print(f"    ├─ Line: {line_number}")
                if is_async:
                    print(f"    └─ Async: YES")
            
            if not method_calls:
                print("  ⚠ No method calls found")
                print("  💡 This might mean:")
                print("     - Method calls weren't parsed/indexed")
                print("     - Method name doesn't match exactly")
                print("     - Try searching in Neo4j instead")
        
        except AttributeError:
            print("  ⚠ search_method_calls() not available in Qdrant client")
            print("  💡 Falling back to manual search...")
            
            # Fallback: Manual search through all classes
            results = search_qdrant_manual(vector_db, method_name, search_project)
        
        return results
    
    except ImportError as e:
        print_result("✗", "Qdrant client", f"Not available: {e}")
        return {"error": f"Qdrant not available: {e}"}
    except Exception as e:
        print_result("✗", "Qdrant search", f"Error: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


def search_qdrant_manual(vector_db, method_name: str, project: str) -> Dict[str, Any]:
    """
    FIXED: Manual search when search_method_calls() isn't available.
    
    Correctly searches the actual Qdrant payload structure.
    """
    print("\n🔍 Search 2: Manual search in Qdrant...")
    
    results = {
        "project": project,
        "method_name": method_name,
        "classes_containing_method": [],
        "method_calls_found": [],
        "total_calls": 0
    }
    
    try:
        # Get ALL classes from this project
        from qdrant_client.models import Filter, FieldCondition, MatchValue
        
        all_points = vector_db.client.scroll(
            collection_name=vector_db.collection_name,
            scroll_filter=Filter(must=[
                FieldCondition(key='type', match=MatchValue(value='java_class')),
                FieldCondition(key='project', match=MatchValue(value=project))
            ]),
            limit=10000,
            with_payload=True,
            with_vectors=False
        )
        
        points, _ = all_points
        print(f"  ℹ Scanning {len(points)} classes...")
        
        # Scan each class for method_calls
        for point in points:
            payload = point.payload
            class_name = payload.get('name', 'Unknown')
            
            # Check if class has method_calls field
            method_calls = payload.get('method_calls', [])
            
            if not method_calls:
                continue
            
            # Look for calls to our target method
            for call in method_calls:
                callee_method = call.get('callee_method', '')
                
                if method_name.lower() in callee_method.lower():
                    results["method_calls_found"].append({
                        "caller_class": class_name,
                        "caller_method": call.get('caller_method', 'Unknown'),
                        "callee_service": call.get('callee_service', 'Unknown'),
                        "callee_method": callee_method,
                        "callee_type": call.get('callee_type', 'Unknown'),
                        "line_number": call.get('line_number', 0),
                        "is_async": call.get('is_async', False),
                        "is_conditional": call.get('is_conditional', False)
                    })
                    results["total_calls"] += 1
        
        print(f"  ✓ Found {results['total_calls']} method calls")
        
        # Display results
        for call in results["method_calls_found"][:10]:
            print(f"  ✓ {call['caller_class']}.{call['caller_method']}()")
            print(f"    ├─ Calls: {call['callee_type']}.{call['callee_method']}()")
            print(f"    └─ Line: {call['line_number']}")
        
        if results['total_calls'] > 10:
            print(f"  ... and {results['total_calls'] - 10} more")
        
        if results['total_calls'] == 0:
            print("  ⚠ No method calls found in Qdrant")
            print("  💡 Possible reasons:")
            print("     1. Method calls weren't parsed during ingestion")
            print("     2. Check if 'method_calls' field exists in payloads")
            print("     3. Verify parser v5.0+ was used (has method call tracking)")
    
    except Exception as e:
        print(f"  ✗ Manual search failed: {e}")
        import traceback
        traceback.print_exc()
    
    return results


# ========================================
# NEO4J SEARCH (unchanged)
# ========================================

def search_neo4j_for_method_calls(method_name: str, project: str = None) -> Dict[str, Any]:
    """
    Search Neo4j graph for method call relationships.
    """
    print_section(f"SEARCHING NEO4J FOR '{method_name}'")
    
    try:
        from clients.graph_service import driver
        
        print_result("✓", "Neo4j client", "Connected")
        
        results = {
            "method_name": method_name,
            "project": project,
            "methods_calling_target": [],
            "target_method_details": None,
            "call_chain": []
        }
        
        with driver.session() as session:
            # Query 1: Find the target method node
            print("\n🔍 Query 1: Finding target method...")
            
            query1 = """
            MATCH (m:Method)
            WHERE toLower(m.name) CONTAINS toLower($method_name)
            RETURN m.name AS name, 
                   m.return_type AS return_type,
                   m.parameters AS parameters,
                   m.complexity AS complexity,
                   m.line_number AS line_number,
                   elementId(m) AS id
            LIMIT 5
            """
            
            method_results = session.run(query1, method_name=method_name)
            target_methods = []
            
            for record in method_results:
                method_info = {
                    "name": record["name"],
                    "return_type": record["return_type"],
                    "parameters": record["parameters"],
                    "complexity": record["complexity"],
                    "line_number": record["line_number"],
                    "id": record["id"]
                }
                target_methods.append(method_info)
                print(f"  ✓ Found: {record['name']}()")
                print(f"    └─ Line: {record['line_number']}, Complexity: {record['complexity']}")
            
            if not target_methods:
                print("  ⚠ Target method not found in Neo4j")
                return results
            
            # Use first match as target
            results["target_method_details"] = target_methods[0]
            target_method_id = target_methods[0]["id"]
            
            # Query 2: Find methods that CALL the target method
            print(f"\n🔍 Query 2: Finding methods that call {target_methods[0]['name']}()...")
            
            query2 = """
            MATCH (caller:Method)-[r:CALLS]->(target:Method)
            WHERE elementId(target) = $target_id
            RETURN caller.name AS caller_name,
                   caller.line_number AS caller_line,
                   r.line_number AS call_line,
                   r.is_async AS is_async,
                   r.is_conditional AS is_conditional
            """
            
            caller_results = session.run(query2, target_id=target_method_id)
            
            for record in caller_results:
                caller_info = {
                    "caller_method": record["caller_name"],
                    "caller_line": record["caller_line"],
                    "call_line": record["call_line"],
                    "is_async": record["is_async"],
                    "is_conditional": record["is_conditional"]
                }
                results["methods_calling_target"].append(caller_info)
                
                print(f"  ✓ {record['caller_name']}()")
                print(f"    ├─ Calls at line: {record['call_line']}")
                if record["is_async"]:
                    print(f"    ├─ Type: ASYNC")
                if record["is_conditional"]:
                    print(f"    └─ Conditional: YES")
            
            if not results["methods_calling_target"]:
                print("  ⚠ No methods call this method")
            
            # Query 3: Get full call chain
            print(f"\n🔍 Query 3: Finding call chain (depth 3)...")
            
            query3 = """
            MATCH path = (root:Method)-[:CALLS*1..3]->(target:Method)
            WHERE elementId(target) = $target_id
            RETURN [node IN nodes(path) | {
                name: node.name,
                line: node.line_number
            }] AS chain_nodes,
            length(path) AS depth
            ORDER BY depth DESC
            LIMIT 10
            """
            
            chain_results = session.run(query3, target_id=target_method_id)
            
            for record in chain_results:
                chain = {
                    "depth": record["depth"],
                    "nodes": record["chain_nodes"]
                }
                results["call_chain"].append(chain)
                
                print(f"  ✓ Chain (depth {record['depth']}):")
                for i, node in enumerate(record["chain_nodes"]):
                    indent = "    " + ("  " * i)
                    arrow = "└─>" if i > 0 else "  "
                    print(f"{indent}{arrow} {node['name']}()")
            
            if not results["call_chain"]:
                print("  ⚠ No call chains found")
        
        return results
    
    except ImportError as e:
        print_result("✗", "Neo4j client", f"Not available: {e}")
        return {"error": f"Neo4j not available: {e}"}
    except Exception as e:
        print_result("✗", "Neo4j search", f"Error: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}


# ========================================
# COMBINED SEARCH
# ========================================

def search_method_calls(method_name: str, project: str = None):
    """
    Search both Qdrant and Neo4j for method call information.
    """
    print("\n" + "╔" + "=" * 78 + "╗")
    print(f"║  METHOD CALL SEARCH (FIXED): '{method_name}'".ljust(79) + "║")
    print("╚" + "=" * 78 + "╝")
    
    # Search Qdrant
    qdrant_results = search_qdrant_for_method_calls(method_name, project)
    
    # Search Neo4j
    neo4j_results = search_neo4j_for_method_calls(method_name, project)
    
    # Summary
    print_section("SUMMARY")
    
    print("\n📊 Results from Qdrant:")
    if "error" not in qdrant_results:
        print(f"  Total method calls found: {qdrant_results.get('total_calls', 0)}")
        if qdrant_results.get('total_calls', 0) == 0:
            print("  ⚠ No results - possible causes:")
            print("     • Method calls not indexed (check ingestion logs)")
            print("     • Parser version < 5.0 (doesn't track method calls)")
            print("     • Method name mismatch")
    else:
        print(f"  ✗ {qdrant_results['error']}")
    
    print("\n📊 Results from Neo4j:")
    if "error" not in neo4j_results:
        print(f"  Target method found:       {'✓' if neo4j_results['target_method_details'] else '✗'}")
        print(f"  Methods calling target:    {len(neo4j_results['methods_calling_target'])}")
        print(f"  Call chains found:         {len(neo4j_results['call_chain'])}")
    else:
        print(f"  ✗ {neo4j_results['error']}")
    
    # Recommendations
    print("\n💡 Recommendations:")
    
    qdrant_count = qdrant_results.get('total_calls', 0)
    neo4j_count = len(neo4j_results.get('methods_calling_target', []))
    
    if neo4j_count > 0 and qdrant_count == 0:
        print("  ⚠ Neo4j has results but Qdrant doesn't")
        print("  → Qdrant may not have method_calls indexed")
        print("  → Re-run ingestion with parser v5.0+")
        print("  → Or use Neo4j for method call queries")
    elif neo4j_count == 0 and qdrant_count > 0:
        print("  ⚠ Qdrant has results but Neo4j doesn't")
        print("  → Neo4j may not have CALLS relationships")
        print("  → Check graph ingestion logs")
    elif neo4j_count > 0 and qdrant_count > 0:
        print("  ✓ Both databases have results!")
        print("  → Cross-reference for validation")
    else:
        print("  ⚠ No results in either database")
        print("  → Method may not exist")
        print("  → Or wasn't parsed during ingestion")
    
    print("\n" + "=" * 80)
    
    # Save results to file
    output_file = f"method_call_search_{method_name}_FIXED.json"
    with open(output_file, 'w') as f:
        json.dump({
            "method_name": method_name,
            "project": project,
            "qdrant_results": qdrant_results,
            "neo4j_results": neo4j_results
        }, f, indent=2, default=str)
    
    print(f"\n💾 Full results saved to: {output_file}")
    print()


# ========================================
# MAIN
# ========================================

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("""
Usage: python search_method_calls_FIXED.py <method_name> [project]

Examples:
  python search_method_calls_FIXED.py changeProfile
  python search_method_calls_FIXED.py updateUser WaivingFeesManagement

FIXES:
  ✓ Correctly queries Qdrant's method_calls field
  ✓ Uses manual fallback if needed
  ✓ Better error messages
  ✓ Recommendations for missing data
        """)
        sys.exit(1)
    
    method_name = sys.argv[1]
    project = sys.argv[2] if len(sys.argv) > 2 else None
    
    search_method_calls(method_name, project)
